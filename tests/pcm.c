// Test-only libasound boundary. Never delegate a stream open to hardware.
// The real library parses the private config and allocates info/param objects.
#define _GNU_SOURCE
#include <alsa/asoundlib.h>
#include <dlfcn.h>
#include <signal.h>
#include <time.h>
#include <sys/eventfd.h>
#include <sys/syscall.h>
#include <unistd.h>

// Optional process measurements for tests/benchmark.py. Keep all output
// outside the timed sample calls. No production hooks or timing thresholds.
static const char *profile, *test_case;
static int measuring, isolated_slot, cpu_audit, period_io, echo_taps, sparse_taps;
static int trial, dry_input, invalidated, guard_fd = -1;
static int16_t stimulus[48000][2];
static uint64_t poll_calls, poll_events;
static uint64_t configured, first_io, last_io, sample_cpu, sample_calls;

__attribute__((constructor)) static void enable_measurements(void) {
    profile = getenv("AE7_PROFILE");
    const char *quantum = getenv("AE7_CPU_QUANTUM");
    cpu_audit = profile && quantum;
    period_io = cpu_audit && !strcmp(quantum, "period");
    test_case = getenv("AE7_CASE");
    trial = test_case && !strncmp(test_case, "period-", 7);
    dry_input = getenv("AE7_FIXTURE_DRY") != NULL;
    measuring = test_case && !strncmp(test_case, "marker", 6);
    if (measuring) {
        if (!strcmp(test_case, "marker-echo-183")) echo_taps = 183;
        if (!strcmp(test_case, "marker-echo-184")) echo_taps = 184;
        if (!strcmp(test_case, "marker-sparse-327")) sparse_taps = 327;
        if (!strcmp(test_case, "marker-sparse-328")) sparse_taps = 328;
    }
    isolated_slot = test_case && !strncmp(test_case, "slot", 4);
}

static uint64_t cpu_ns(void) {
    struct timespec ts;
    assert(!clock_gettime(CLOCK_THREAD_CPUTIME_ID, &ts));
    return (uint64_t)ts.tv_sec * 1000000000 + ts.tv_nsec;
}

// One unpaced duplex second, bounded by 96 kHz at 32 frames plus
// drain. Stamp positive-timeout wait entries and the first close only.
static struct { uint64_t wall, thread, calls; } stamps[4096];
static unsigned stamped;

static void stamp(void) {
    assert(stamped < sizeof stamps / sizeof *stamps);
    struct timespec now;
    assert(!clock_gettime(CLOCK_MONOTONIC, &now));
    stamps[stamped].wall = (uint64_t)now.tv_sec * 1000000000 + now.tv_nsec;
    stamps[stamped].thread = cpu_ns();
    stamps[stamped++].calls = sample_calls;
}

__attribute__((destructor)) static void emit_measurements(void) {
    if (!profile) return;
    uint64_t post = cpu_audit && last_io ? cpu_ns() - last_io : 0;
    FILE *f = fopen("/proc/self/status", "r");
    assert(f);
    char line[256];
    unsigned high = 0;
    while (fgets(line, sizeof line, f))
        if (sscanf(line, "VmHWM: %u", &high) == 1) break;
    assert(high && !fclose(f));
    f = fopen(profile, "w");
    assert(f);
    fprintf(f, "%u %lu %lu %lu %lu %lu %lu\n", high, first_io ? first_io - configured : 0,
            last_io ? last_io - first_io : 0, sample_cpu, sample_calls, poll_calls, poll_events);
    if (cpu_audit) fprintf(f, "%lu\n", post);
    for (unsigned i = 1; i < stamped; ++i)
        fprintf(f, "%lu %lu %lu\n", stamps[i].wall - stamps[i-1].wall,
                stamps[i].thread - stamps[i-1].thread, stamps[i].calls - stamps[i-1].calls);
    assert(!fclose(f));
}

struct stream {
    long card, device;
    snd_pcm_stream_t direction;
    unsigned rate, channels;
    snd_pcm_uframes_t period, buffer;
    snd_pcm_format_t format;
    int applied, started, drain_pending;
    unsigned calls, frames, peak[6], crossings[6];
    int previous[6];
    FILE *bytes;
    int ready[2], observed;
    unsigned descriptors;
};

static const snd_pcm_info_t *stream_info;
static struct stream *active;
static const snd_pcm_hw_params_t *current;

static int scenario(const char *name) {
    return test_case && test_case[0] && !strcmp(test_case, name);
}

static int carrier(void) {
    return test_case && !strncmp(test_case, "burst", 5);
}

// Referenced only by tests/receiver.blood.in in the linked fixture build.
int snd_ae7_receiver_channels(void) {
    if (!carrier() || !getenv("AE7_ROOT") || scenario("burst-no-receiver")) return 0;
    if (scenario("burst-lost") && active && active->frames) return 0;
    if (scenario("burst-unlock") && active && active->applied) return 0;
    return scenario("burst-51") ? 6 : 2;
}

static void record(const char *fmt, ...) {
    FILE *file = fopen(getenv("AE7_PCM_LOG"), "a");
    assert(file);
    va_list args;
    va_start(args, fmt);
    vfprintf(file, fmt, args);
    va_end(args);
    fclose(file);
}

static const char *label(snd_pcm_stream_t direction) {
    return direction == SND_PCM_STREAM_PLAYBACK ? "playback" : "capture";
}

// Real eventfds exercise poll(2). The clock-* cases replace monotonic time
// only after descriptor setup so no assertion depends on host scheduling.
static int scripted, draining, permission_expired;
#define NS_PER_MS UINT64_C(1000000)
#define NS_PER_SECOND UINT64_C(1000000000)
static uint64_t elapsed;  // monotonic nanoseconds
static unsigned waits;

int clock_gettime(clockid_t id, struct timespec *time) {
    if (scripted && id == CLOCK_MONOTONIC) {
        time->tv_sec = (time_t)(elapsed / NS_PER_SECOND);
        time->tv_nsec = (long)(elapsed % NS_PER_SECOND);
        return 0;
    }
    static int (*original)(clockid_t, struct timespec *);
    if (!original) original = dlsym(RTLD_NEXT, "clock_gettime");
    int rc = original(id, time);
    if (!rc && permission_expired && id == CLOCK_MONOTONIC) time->tv_sec += 15;
    return rc;
}

static int simulate_wait(struct pollfd *fds, nfds_t count, uint64_t timeout, int precise) {
    if (profile && trial && scenario("period-timed")) {
        assert(!scripted && count == 4);
        stamp();
    }
    ++waits;
    assert(waits <= 200000 && timeout > 0 && timeout <= 250 * NS_PER_MS);
    if (scenario("poll-bad")) { errno = EIO; return -1; }
    if (scenario("interrupt-once") && waits == 2) { errno = EINTR; return -1; }
    // A ready peer must not be held back by an intermittent direction.
    // Keep both real eventfds and let the regular decoder interpret them.
    if (trial && (scenario("period-wait-input") || scenario("period-wait-output"))) {
        assert(count == 4);
        int rc = syscall(SYS_poll, fds, count, 0);
        assert(rc >= 0);
        if (fds[2].revents && fds[3].revents && waits % 4) {
            fds[scenario("period-wait-input") ? 3 : 2].revents = 0;
            --rc;
        }
        record("turn %u %d %d\n", waits, !!fds[2].revents, !!fds[3].revents);
        return rc;
    }
    if (!scripted) {
        if (!precise) return syscall(SYS_poll, fds, count, (int)(timeout / NS_PER_MS));
        struct timespec delay = {.tv_nsec = (long)timeout};
        return syscall(SYS_ppoll, fds, count, &delay, NULL, _NSIG / 8);
    }
    if (scenario("clock-edge-cancel") && count == 3 && !fds[2].events) raise(SIGTERM);
    if (scenario("clock-final-fraction")) {
        if (waits == 1) { elapsed = 249500000; errno = EINTR; return -1; }
        assert(waits == 2 && timeout == 500000);
        record("final wait expired\n");
        elapsed += timeout;
        return 0;
    }
    if (scenario("clock-interrupted")) { elapsed += 25 * NS_PER_MS; errno = EINTR; return -1; }
    if (scenario("clock-cancel")) raise(SIGTERM);
    if (scenario("clock-wait")) { elapsed += timeout; return 0; }
    int ready = syscall(SYS_poll, fds, count, 0);
    if (!ready) elapsed += timeout;
    else if (scenario("clock-read") || scenario("clock-write") || scenario("clock-overall") ||
             (scenario("clock-drain") && draining)) elapsed += 25 * NS_PER_MS;
    else if (scenario("clock-zero") || scenario("clock-null")) assert(waits < 100);
    return ready;
}

int poll(struct pollfd *fds, nfds_t count, int timeout) {
    // The one-shot terminal review precedes any stream descriptors.
    if (dry_input && count == 2 && timeout == 2000) {
        int rc = syscall(SYS_poll, fds, count, timeout);
        if (rc > 0 && scenario("period-expire-review")) permission_expired = 1;
        return rc;
    }
    // Remember the playback or duplex guard only when monitored.
    if (trial && count == (dry_input ? 3u : 4u) && !invalidated) guard_fd = fds[1].fd;
    if (invalidated && guard_fd >= 0) {
        for (nfds_t i = 0; i < count; ++i) {
            if (fds[i].fd != guard_fd) continue;
            fds[i].revents = POLLIN;
            return 1;
        }
    }
    int rc = count < 2 || timeout <= 0 ? (int)syscall(SYS_poll, fds, count, timeout) :
                                        simulate_wait(fds, count, (uint64_t)timeout * NS_PER_MS, 0);
    poll_calls++;
    if (rc > 0) ++poll_events;
    return rc;
}

int ppoll(struct pollfd *fds, nfds_t count, const struct timespec *timeout, const sigset_t *mask) {
    assert(count >= 2 && timeout && !mask && timeout->tv_sec == 0 && timeout->tv_nsec > 0);
    int rc = simulate_wait(fds, count, (uint64_t)timeout->tv_nsec, 1);
    poll_calls++;
    if (rc > 0) ++poll_events;
    return rc;
}

int snd_pcm_poll_descriptors_count(snd_pcm_t *pcm) {
    struct stream *s = (struct stream *)pcm;
    assert(s->applied);
    scripted = getenv("AE7_CASE") && !strncmp(getenv("AE7_CASE"), "clock-", 6);
    if (scenario("no-fds")) return 0;
    if (scenario("many-fds")) return 1000000;
    return scenario("multi-descriptor") ? 2 : 1;
}

int snd_pcm_poll_descriptors(snd_pcm_t *pcm, struct pollfd *fds, unsigned count) {
    struct stream *s = (struct stream *)pcm;
    assert(count == (unsigned)snd_pcm_poll_descriptors_count(pcm));
    if (scenario("fill-error")) return -EIO;
    if (scenario("short-fds")) return 0;
    s->descriptors = count;
    if (scenario("reference-check")) assert(!setenv("AE7_PREPARED", "yes", 1));
    for (unsigned i = 0; i < count; ++i) {
        s->ready[i] = eventfd(1, EFD_NONBLOCK | EFD_CLOEXEC);
        assert(s->ready[i] >= 0);
        // Raw direction intentionally differs from decoded direction.
        fds[i] = (struct pollfd){scenario("bad-fd") ? -1 : s->ready[i],
            s->direction == SND_PCM_STREAM_CAPTURE ? POLLOUT : POLLIN, 0};
    }
    return (int)count;
}

int snd_pcm_poll_descriptors_revents(snd_pcm_t *pcm, struct pollfd *fds, unsigned count,
                                      unsigned short *events) {
    struct stream *s = (struct stream *)pcm;
    assert(count == s->descriptors);
    *events = 0;
    for (unsigned i = 0; i < count; ++i) {
        assert(fds[i].fd == s->ready[i]);
        assert(fds[i].events == (s->direction == SND_PCM_STREAM_CAPTURE ? POLLOUT : POLLIN));
        if (fds[i].revents) *events |= s->direction == SND_PCM_STREAM_CAPTURE ? POLLIN : POLLOUT;
    }
    if (!*events) return 0;
    if (trial && scenario("period-ready") && s->direction == SND_PCM_STREAM_PLAYBACK) raise(SIGINT);
    if (scenario("period-expire-ready")) permission_expired = 1;
    if (!s->observed++ && (scenario("multi-descriptor") || scenario("interrupt-once") || scenario("drain-setup")))
        record("observed readiness %s\n", label(s->direction));
    if (scenario("revents-error")) return -EIO;
    if (scenario("clock-null")) *events = 0;
    if (scenario("poll-hup")) *events = POLLHUP;
    if (scenario("poll-invalid")) *events = POLLNVAL;
    if (scenario("poll-suspend") || scenario("poll-xrun") || scenario("poll-err") ||
        (scenario("drain-setup") && s->drain_pending)) *events = POLLERR;
    return 0;
}

int snd_pcm_open_lconf(snd_pcm_t **pcm, const char *name, snd_pcm_stream_t direction,
                       int mode, snd_config_t *config) {
    snd_config_t *node, *key;
    const char *type;
    long card, device;
    if (mode != SND_PCM_NONBLOCK || snd_config_searchv(config, &node, "pcm", name, NULL)
        || snd_config_search(node, "type", &key) || snd_config_get_string(key, &type)
        || strcmp(type, "hw")
        || snd_config_search(node, "card", &key) || snd_config_get_integer(key, &card)
        || snd_config_search(node, "device", &key) || snd_config_get_integer(key, &device))
        return -EINVAL;
    record("open %ld %ld %s\n", card, device, label(direction));
    if (scenario("busy") && direction == SND_PCM_STREAM_CAPTURE)
        return -EBUSY;
    struct stream *s = calloc(1, sizeof(*s));
    assert(s);
    s->card = card;
    s->device = device;
    s->direction = direction;
    *pcm = (snd_pcm_t *)s;
    return 0;
}

int snd_pcm_close(snd_pcm_t *pcm) {
    if (profile && first_io && !last_io) {
        if (stamped) stamp();
        last_io = cpu_ns();
    }
    struct stream *s = (struct stream *)pcm;
    if (scenario("clock-null") || scenario("clock-zero") || scenario("clock-edge-stall"))
        record("polls=%u\n", waits);
    for (unsigned i = 0; i < s->descriptors; ++i) assert(!close(s->ready[i]));
    record("close %s\n", label(s->direction));
    if (carrier()) assert(!setenv("AE7_CLOSED", "1", 1));
    if (((struct stream *)pcm)->bytes) assert(!fclose(((struct stream *)pcm)->bytes));
    free(pcm);
    active = NULL;
    stream_info = NULL;
    return scenario("bad-close") || scenario("reject-close") || scenario("multiple-errors") ||
           scenario("period-cleanup") ? -EIO : 0;
}

snd_pcm_type_t snd_pcm_type(snd_pcm_t *pcm) {
    assert(pcm);
    return scenario("plugin") ? SND_PCM_TYPE_PLUG : SND_PCM_TYPE_HW;
}

int snd_pcm_info(snd_pcm_t *pcm, snd_pcm_info_t *info) {
    active = (struct stream *)pcm;
    stream_info = info;
    snd_pcm_info_set_device(info, active->device);
    snd_pcm_info_set_stream(info, active->direction);
    int mismatch = scenario("subdevice-open") ||
                   (active->applied && active->direction == SND_PCM_STREAM_CAPTURE &&
                    scenario("subdevice-reserved"));
    snd_pcm_info_set_subdevice(info, mismatch ? 1 : 0);
    return 0;
}

// Control-side enumeration still uses the real ALSA getters.
unsigned snd_pcm_info_get_subdevices_count(const snd_pcm_info_t *info) {
    if (info == stream_info)
        return active->applied && scenario("subdevice-count-changed") ? 2 : 1;
    unsigned (*real)(const snd_pcm_info_t *) = dlsym(RTLD_NEXT, "snd_pcm_info_get_subdevices_count");
    return real(info);
}

int snd_pcm_info_get_card(const snd_pcm_info_t *info) {
    if (info == stream_info)
        return active->card;
    int (*real)(const snd_pcm_info_t *) = dlsym(RTLD_NEXT, "snd_pcm_info_get_card");
    return real(info);
}

const char *snd_pcm_info_get_name(const snd_pcm_info_t *info) {
    if (info == stream_info) {
        if (scenario("replaced")) return "Unrelated";
        if (active->device == 1) return "CA0132 Digital";
        if (active->device == 2) return "CA0132 What U Hear";
        return "CA0132 Analog";
    }
    const char *(*real)(const snd_pcm_info_t *) = dlsym(RTLD_NEXT, "snd_pcm_info_get_name");
    return real(info);
}

int snd_pcm_hw_params_any(snd_pcm_t *pcm, snd_pcm_hw_params_t *params) {
    assert(active == (struct stream *)pcm && params);
    current = NULL;
    return 1;
}

int snd_pcm_hw_params_set_access(snd_pcm_t *pcm, snd_pcm_hw_params_t *p, snd_pcm_access_t a) {
    assert(active == (struct stream *)pcm && p && a == SND_PCM_ACCESS_RW_INTERLEAVED);
    return 0;
}

int snd_pcm_hw_params_set_format(snd_pcm_t *pcm, snd_pcm_hw_params_t *p, snd_pcm_format_t f) {
    assert(active == (struct stream *)pcm && p);
    active->format = f;
    return 0;
}

int snd_pcm_hw_params_set_rate(snd_pcm_t *pcm, snd_pcm_hw_params_t *p, unsigned r, int dir) {
    assert(active == (struct stream *)pcm && p && !dir);
    active->rate = r;
    return scenario("reject") || scenario("reject-close") ? -EINVAL : 0;
}

int snd_pcm_hw_params_set_channels(snd_pcm_t *pcm, snd_pcm_hw_params_t *p, unsigned c) {
    assert(active == (struct stream *)pcm && p);
    active->channels = c;
    return 0;
}

int snd_pcm_hw_params_set_period_size(snd_pcm_t *pcm, snd_pcm_hw_params_t *p,
                                      snd_pcm_uframes_t n, int dir) {
    assert(active == (struct stream *)pcm && p && dir == 0);
    active->period = n;
    return 0;
}

int snd_pcm_hw_params_set_buffer_size(snd_pcm_t *pcm, snd_pcm_hw_params_t *p,
                                      snd_pcm_uframes_t n) {
    assert(active == (struct stream *)pcm && p);
    active->buffer = n;
    return 0;
}

int snd_pcm_hw_params(snd_pcm_t *pcm, snd_pcm_hw_params_t *p) {
    assert(active == (struct stream *)pcm && p);
    if (carrier()) {
        assert(active->device == 1 && active->direction == SND_PCM_STREAM_PLAYBACK);
        assert(active->channels == 2 && active->format == SND_PCM_FORMAT_S16_LE && active->rate == 48000);
        assert(!getenv("AE7_NONAUDIO") && !getenv("AE7_OPTICAL_ON"));
        if (scenario("burst-config")) return -EINVAL;
    }
    if (!active->period || !active->buffer || scenario("allocation"))
        return -ENOMEM;
    active->applied = 1;
    if (scenario("cancel-config")) raise(SIGINT);
    if (scenario("period-expire-config")) permission_expired = 1;
    if (getenv("AE7_CASE") && !strncmp(getenv("AE7_CASE"), "after-", 6))
        assert(!setenv("AE7_CONFIGURED", "yes", 1));
    record("params %u %s %u\n", active->rate, snd_pcm_format_name(active->format), active->channels);
    if (scenario("timing"))
        record("period=%lu buffer=%lu\n", active->period, active->buffer);
    return 0;
}

int snd_pcm_hw_params_current(snd_pcm_t *pcm, snd_pcm_hw_params_t *p) {
    assert(active == (struct stream *)pcm && p && active->applied);
    current = p;
    return 0;
}

int snd_pcm_hw_params_get_channels(const snd_pcm_hw_params_t *p, unsigned *c) {
    assert(current == p);
    *c = active->channels;
    return 0;
}

int snd_pcm_hw_params_get_format(const snd_pcm_hw_params_t *p, snd_pcm_format_t *f) {
    assert(current == p);
    *f = active->format;
    return 0;
}

int snd_pcm_hw_params_get_rate(const snd_pcm_hw_params_t *p, unsigned *r, int *dir) {
    assert(current == p);
    *r = active->rate + scenario("drift");
    *dir = 0;
    return 0;
}

int snd_pcm_hw_params_get_period_size(const snd_pcm_hw_params_t *p, snd_pcm_uframes_t *n, int *dir) {
    assert(current == p);
    *n = active->period;
    *dir = 0;
    return 0;
}

int snd_pcm_hw_params_get_buffer_size(const snd_pcm_hw_params_t *p, snd_pcm_uframes_t *n) {
    assert(current == p);
    if (profile) configured = cpu_ns();
    *n = active->buffer + scenario("buffer-drift");
    return 0;
}

int snd_pcm_format_width(snd_pcm_format_t f) {
    int (*real)(snd_pcm_format_t) = dlsym(RTLD_NEXT, "snd_pcm_format_width");
    return scenario("wrong-width") ? 20 : real(f);
}

int snd_pcm_format_physical_width(snd_pcm_format_t f) {
    int (*real)(snd_pcm_format_t) = dlsym(RTLD_NEXT, "snd_pcm_format_physical_width");
    return scenario("wrong-storage") ? 24 : real(f);
}

int snd_pcm_hw_params_get_access(const snd_pcm_hw_params_t *p, snd_pcm_access_t *access) {
    assert(current == p);
    *access = scenario("bad-access") ? SND_PCM_ACCESS_MMAP_INTERLEAVED : SND_PCM_ACCESS_RW_INTERLEAVED;
    return 0;
}

int snd_pcm_hw_params_get_subformat(const snd_pcm_hw_params_t *p, snd_pcm_subformat_t *sub) {
    assert(current == p);
    if (scenario("sub-error")) return -EIO;
    *sub = SND_PCM_SUBFORMAT_STD;
    if (scenario("sub-unknown")) *sub = SND_PCM_SUBFORMAT_UNKNOWN;
    if (scenario("sub-24") || scenario("contradiction")) *sub = SND_PCM_SUBFORMAT_MSBITS_24;
    return 0;
}

int snd_pcm_hw_params_get_sbits(const snd_pcm_hw_params_t *p) {
    assert(current == p);
    if (scenario("sbits-unknown")) return 0;
    if (scenario("bad-sbits")) return 33;
    if (scenario("sbits-32") || scenario("contradiction")) return 32;
    return active->format == SND_PCM_FORMAT_S16_LE ? 16 : 24;
}

int snd_pcm_prepare(snd_pcm_t *pcm) {
    assert(carrier() && active == (struct stream *)pcm && active->applied);
    assert(getenv("AE7_NONAUDIO") && !getenv("AE7_OPTICAL_ON"));
    record("prepare non-audio\n");
    if (scenario("burst-prepare")) return -EIO;
    assert(!setenv("AE7_PREPARED", "1", 1));
    return 0;
}

int snd_pcm_start(snd_pcm_t *pcm) {
    struct stream *s = (struct stream *)pcm;
    assert(s->direction == SND_PCM_STREAM_CAPTURE && s->applied);
    record("start capture\n");
    s->started = 1;
    return scenario("start-error") ? -EIO : 0;
}

// Force short transfers and a transient EAGAIN even on successful runs.
static long transfer(struct stream *s, unsigned long requested) {
    assert((s->format == SND_PCM_FORMAT_S16_LE || s->format == SND_PCM_FORMAT_S32_LE) && s->applied);
    assert(s->rate == 44100 || s->rate == 48000 || s->rate == 88200 || s->rate == 96000);
    assert(requested && requested <= s->buffer);
    if (trial && !scenario("period-short") && !scenario("period-partial") && !scenario("period-empty")) {
        if (scenario("period-paced") || scenario("period-timed"))
            return (long)(requested > s->period ? s->period : requested);
        if (scenario("period-pending") && s->direction == SND_PCM_STREAM_CAPTURE && requested > 37)
            return 37;
        return requested;
    }
    if (carrier()) {
        assert(getenv("AE7_NONAUDIO") && getenv("AE7_OPTICAL_ON"));
        assert(s->frames % 1536 + requested <= 1536);
        if (scenario("burst-xrun") && s->frames) return -EPIPE;
        if (scenario("burst-whole")) { ++s->calls; return requested; }
    }
    if (measuring) {
        if (!s->calls++) return -EAGAIN;
        if (s->direction == SND_PCM_STREAM_PLAYBACK) return requested;
        if (scenario("marker-tail") && s->frames >= 42000) return -ENODEV;
        if (scenario("marker-xrun")) return -EPIPE;
        return requested > 31 ? 31 : (long)requested;
    }
    if (scenario("clock-write") && s->direction == SND_PCM_STREAM_PLAYBACK) return -EAGAIN;
    if (scenario("clock-read") && s->direction == SND_PCM_STREAM_CAPTURE) return -EAGAIN;
    if (scenario("clock-edge-stall")) return 0;
    if (scenario("clock-edge") || scenario("clock-edge-cancel")) {
        assert(s->period == 32 && s->buffer == 64);
        uint64_t period = s->period * NS_PER_SECOND / s->rate;
        if (s->frames == s->period) {
            // A wake with EAGAIN, then zero. Readiness returns a quarter
            // period later. A whole buffer with no service loses the stream.
            if (elapsed >= 2 * period) return -EPIPE;
            if (elapsed < period / 4) return s->calls++ ? 0 : -EAGAIN;
            record("resumed %s\n", label(s->direction));
        }
        return (long)(requested > s->period ? s->period : requested);
    }
    if (scenario("clock-zero")) return 0;
    if (scenario("clock-drain") && s->direction == SND_PCM_STREAM_PLAYBACK) return requested;
    if (scenario("clock-late")) { elapsed += 250 * NS_PER_MS; return requested; }
    if (scenario("suspend")) return -ESTRPIPE;
    if (scenario("multiple-errors") && s->direction == SND_PCM_STREAM_CAPTURE) return -EPIPE;
    if (scenario("xrun") || scenario("slot-xrun")) return -EPIPE;
    if (scenario("lost")) return -ENODEV;
    if (scenario("invalid-count")) return requested + 1;
    if (scenario("stall") || !s->calls++) return -EAGAIN;
    if (period_io) return (long)(requested > s->period ? s->period : requested);
    return requested > 37 ? 37 : (long)requested;
}

static unsigned expected_peak(void) {
    if (scenario("peak-256")) return 256;
    if (scenario("peak-512")) return 512;
    return 32;
}

static long accept_samples(snd_pcm_t *pcm, const void *data, unsigned long count) {
    struct stream *s = (struct stream *)pcm;
    assert(s->direction == SND_PCM_STREAM_PLAYBACK && !s->drain_pending);
    long n = transfer(s, count);
    if (n <= 0) return n;
    if (!s->frames && scenario("reference-check")) assert(getenv("AE7_UNMUTED"));
    if (!s->frames) record("write\n");
    if (!s->frames && scenario("cancel-transfer")) raise(SIGINT);
    if (getenv("AE7_BYTES")) {
        if (!s->bytes) s->bytes = fopen(getenv("AE7_BYTES"), "wbx");
        assert(s->bytes);
        size_t stride = s->channels * (s->format == SND_PCM_FORMAT_S16_LE ? 2u : 4u);
        assert(fwrite(data, stride, n, s->bytes) == (size_t)n);
    }
    if (measuring) {
        assert(s->channels == 2 && s->format == SND_PCM_FORMAT_S16_LE);
        assert(s->frames + n <= 48000);
        if (!s->frames && scenario("marker-cancel")) raise(SIGINT);
        memcpy(&stimulus[s->frames], data, (size_t)n * sizeof(stimulus[0]));
        s->frames += n;
        return n;
    }
    if (carrier()) {
        if (scenario("burst-cancel")) raise(SIGTERM);
        if (scenario("burst-drift")) assert(!setenv("AE7_GUARD_DRIFT", "1", 1));
        s->frames += n;
        return n;
    }
    if (scenario("program") || isolated_slot || dry_input) {
        s->frames += n;
        return n;
    }
    unsigned limit = expected_peak() * (s->format == SND_PCM_FORMAT_S16_LE ? 1 : 65536);
    for (long i = 0; i < n; i++, s->frames++) {
        unsigned slot = s->frames / (s->rate / 2), offset = s->frames % (s->rate / 2);
        for (unsigned c = 0; c < s->channels; c++) {
            long j = i * s->channels + c;
            int value = s->format == SND_PCM_FORMAT_S16_LE ? ((const int16_t *)data)[j]
                                                           : ((const int32_t *)data)[j];
            unsigned level = (unsigned)labs((long)value);
            if (c != slot || offset < s->rate / 10 || offset >= s->rate * 4 / 10) assert(!level);
            if (offset < s->rate * 112 / 1000 || offset >= s->rate * 388 / 1000) assert(level <= limit / 2);
            assert(level <= limit);
            if (level > s->peak[c]) s->peak[c] = level;
            if (value > 0 && s->previous[c] <= 0) ++s->crossings[c];
            s->previous[c] = value;
        }
    }
    return n;
}

long snd_pcm_avail(snd_pcm_t *pcm) {
    struct stream *s = (struct stream *)pcm;
    assert(measuring && s->direction == SND_PCM_STREAM_CAPTURE && s->started);
    if (scenario("marker-origin")) return -EIO;
    static int requests;
    ++requests;
    if (scenario("marker-uncertain") && requests >= 3) return 60;
    if (scenario("marker-jitter") && requests >= 3) return 10;
    return 7;
}

// A synthetic cable delays only the submitted stimulus, with deterministic
// background noise. No generated response can precede its playback sample.
static int16_t response(int i, int channel) {
    if (scenario("marker-clip") && i == 130) return INT16_MAX;
    if (i == 47999 && channel == 0 && scenario("marker-rail-left")) return INT16_MIN;
    if (i == 47999 && channel == 1 && scenario("marker-rail-right")) return INT16_MAX;
    int lag = scenario("marker-limit") ? 4800 : scenario("marker-zero") ? 0 : 96;
    if (scenario("marker-out-of-window")) lag = 4801;
    if (scenario("marker-scaled") || scenario("marker-negative")) lag = 4800;
    if (scenario("marker-jitter") && i / 12000 == 1) lag++;
    if (scenario("marker-drift")) lag += 6 * (i / 12000);
    int n = i - lag - 7;
    int noise = (i * 31 + channel) % 5 - 2;
    if (scenario("marker-quiet")) return 0;
    if (n < 0 || scenario("marker-noise") || (scenario("marker-missing") && n >= 28800))
        return noise;
    if (scenario("marker-dropout") && n >= 4920 && n < 4980) return 0;
    int sample = stimulus[n][channel];
    if (echo_taps) {
        int k = (n - 750) % 12000 - 4800;
        if (k >= 511 - echo_taps && k < 511) sample += stimulus[n - 750][channel];
        return (int16_t)sample;
    }
    if (sparse_taps) {
        int k = n % 12000 - 4800;
        if (k < 0 || k >= 511 || k * sparse_taps / 511 == (k + 1) * sparse_taps / 511) return 0;
        return (int16_t)sample;
    }
    if (scenario("marker-two") && n >= 750) sample += stimulus[n - 750][channel];
    if (scenario("marker-inverted")) sample = -sample;
    if (scenario("marker-scaled")) sample *= 1023;
    if (scenario("marker-negative")) sample *= -1023;
    return (int16_t)(sample + noise);
}

static long supply_samples(snd_pcm_t *pcm, void *data, unsigned long count) {
    struct stream *s = (struct stream *)pcm;
    assert(s->direction == SND_PCM_STREAM_CAPTURE && s->started && s->channels == 2);
    int pattern = scenario("rec-pattern");
    int ramp = scenario("rec-ramp");
    if (pattern || scenario("rec-late-xrun")) {
        // Fill every requested byte, including the unaccepted tail and
        // the call that returns EAGAIN. Neither may reach the final file.
        memset(data, 0xa5, count * (s->format == SND_PCM_FORMAT_S16_LE ? 4 : 8));
        if (!pattern && s->frames) return -EPIPE;
    }
    long n = transfer(s, count);
    if (n <= 0 || n > (long)count) return n;
    if (!s->frames) record("read\n");
    if (!s->frames && scenario("rec-cancel")) raise(SIGINT);
    for (long i = 0; i < n; i++, s->frames++) {
        if (pattern) {
            static const int16_t narrow[][2] = {{INT16_MIN, 0}, {INT16_MAX, INT16_MAX},
                                                {INT16_MIN, 0}, {0, 1}, {-1, 0}};
            static const int32_t wide[][2] = {{INT32_MIN, 0}, {INT32_MAX, INT32_MAX},
                                              {INT32_MIN, 0}, {0, 1}, {-1, 0}};
            unsigned j = s->frames % 5;
            if (s->format == SND_PCM_FORMAT_S16_LE)
                memcpy((int16_t *)data + 2 * i, narrow[j], sizeof narrow[j]);
            else
                memcpy((int32_t *)data + 2 * i, wide[j], sizeof wide[j]);
        } else if (ramp) {
            assert(s->frames < 32000);
            int left = (int)s->frames + 1;
            int right = -(left + 50);
            if (s->format == SND_PCM_FORMAT_S16_LE) {
                ((int16_t *)data)[2 * i] = left;
                ((int16_t *)data)[2 * i + 1] = right;
            } else {
                ((int32_t *)data)[2 * i] = left * 65536;
                ((int32_t *)data)[2 * i + 1] = right * 65536;
            }
        } else if (scenario("rec-wire")) {
            if (s->format == SND_PCM_FORMAT_S16_LE) {
                ((int16_t *)data)[2 * i] = INT16_MAX - (int)s->frames;
                ((int16_t *)data)[2 * i + 1] = INT16_MIN + (int)s->frames;
            } else {
                ((int32_t *)data)[2 * i] = INT32_MAX - (int)s->frames;
                ((int32_t *)data)[2 * i + 1] = INT32_MIN + (int)s->frames;
            }
        } else if (measuring) {
            ((int16_t *)data)[2 * i] = response((int)s->frames, 0);
            ((int16_t *)data)[2 * i + 1] = response((int)s->frames, 1);
        } else if (s->format == SND_PCM_FORMAT_S16_LE) {
            ((int16_t *)data)[2 * i] = s->frames == 0 ? 1234 : 0;
            ((int16_t *)data)[2 * i + 1] = s->frames == s->rate - 1 ? INT16_MIN : 0;
        } else {
            ((int32_t *)data)[2 * i] = s->frames == 0 ? INT32_MAX : 0;
            ((int32_t *)data)[2 * i + 1] = s->frames == s->rate - 1 ? INT32_MIN : 0;
        }
    }
    return n;
}

// Log every attempt including EAGAIN. Interrupt inside the simulated call,
// after any accepted samples have reached the fixture and before returning.
static long observed(snd_pcm_t *pcm, unsigned long requested, long rc) {
    if (!trial) return rc;
    struct stream *s = (struct stream *)pcm;
    record("io %s %lu %ld\n", label(s->direction), requested, rc);
    if (s->direction == SND_PCM_STREAM_PLAYBACK) {
        int late = s->frames >= s->buffer + s->period;
        if (scenario("period-expire-write") && rc > 0) permission_expired = 1;
        if (scenario("period-guard") || (late && scenario("period-queued-guard"))) invalidated = 1;
        if ((late && scenario("period-queued")) || scenario("period-write") || scenario("period-empty") ||
            ((scenario("period-partial") || scenario("period-cleanup")) && rc > 0) ||
            (scenario("period-final") && s->frames == s->rate)) raise(SIGINT);
    } else if (scenario("period-read")) raise(SIGINT);
    return rc;
}

long snd_pcm_writei(snd_pcm_t *pcm, const void *data, unsigned long count) {
    if (!profile) return observed(pcm, count, accept_samples(pcm, data, count));
    // The CPU audit measures phase boundaries only. Per-call thread
    // clocks would add two system calls to every successful short I/O.
    uint64_t start = cpu_audit && first_io ? 0 : cpu_ns();
    if (!first_io) first_io = start;
    long n = accept_samples(pcm, data, count);
    if (!cpu_audit) sample_cpu += cpu_ns() - start;
    sample_calls++;
    return n;
}

long snd_pcm_readi(snd_pcm_t *pcm, void *data, unsigned long count) {
    if (!profile) return observed(pcm, count, supply_samples(pcm, data, count));
    // The CPU audit measures phase boundaries only. Per-call thread
    // clocks would add two system calls to every successful short I/O.
    uint64_t start = cpu_audit && first_io ? 0 : cpu_ns();
    if (!first_io) first_io = start;
    long n = supply_samples(pcm, data, count);
    if (!cpu_audit) sample_cpu += cpu_ns() - start;
    sample_calls++;
    return n;
}

int snd_pcm_drain(snd_pcm_t *pcm) {
    struct stream *s = (struct stream *)pcm;
    assert(s->direction == SND_PCM_STREAM_PLAYBACK);
    if (trial && scenario("period-drain")) raise(SIGINT);
    if (carrier()) {
        assert(s->frames && !(s->frames % 1536));
        record("carrier frames=%u calls=%u\n", s->frames, s->calls);
        return 0;
    }
    if (measuring) {
        record("marker frames=%u\n", s->frames);
        return 0;
    }
    if (isolated_slot) {
        assert(s->frames == s->rate / 2);
        record("isolated slot frames=%u\n", s->frames);
        return 0;
    }
    if (scenario("program") || dry_input) {
        record("program frames=%u\n", s->frames);
        return 0;
    }
    assert(s->frames == s->channels * s->rate / 2);
    if (s->drain_pending) return -EBADFD;
    s->drain_pending = 1;
    draining = 1;
    for (unsigned c = 0; c < s->channels; c++) {
        if (s->format == SND_PCM_FORMAT_S16_LE) assert(s->peak[c] == expected_peak());
        else assert(s->peak[c] >= expected_peak() * 65500);
        // 300 ms at 500 Hz or 80 Hz. Quantization can mute one cycle per fade.
        unsigned cycles = c == 5 ? 24 : 150;
        assert(s->crossings[c] >= cycles - 2 && s->crossings[c] <= cycles);
    }
    record("drain frames=%u peak=%u channels=%u\n", s->frames, s->peak[0], s->channels);
    return -EAGAIN;
}

snd_pcm_state_t snd_pcm_state(snd_pcm_t *pcm) {
    struct stream *s = (struct stream *)pcm;
    if (trial) {
        record("state\n");
        if (scenario("period-expire-drain")) permission_expired = 1;
        if (scenario("period-state") || (s->drain_pending && scenario("period-pending"))) raise(SIGINT);
    }
    if (scenario("poll-xrun")) return SND_PCM_STATE_XRUN;
    if (scenario("poll-suspend")) return SND_PCM_STATE_SUSPENDED;
    if (s->drain_pending && scenario("drain-setup")) return SND_PCM_STATE_SETUP;
    if (s->drain_pending && scenario("clock-drain")) return SND_PCM_STATE_DRAINING;
    if (!s->drain_pending)
        return scenario("drain-xrun") ? SND_PCM_STATE_XRUN : SND_PCM_STATE_RUNNING;
    if (scenario("drain-lost")) return SND_PCM_STATE_DISCONNECTED;
    if (scenario("drain-stall") || s->drain_pending++ == 1) return SND_PCM_STATE_DRAINING;
    return SND_PCM_STATE_SETUP;
}

int snd_pcm_drop(snd_pcm_t *pcm) {
    struct stream *s = (struct stream *)pcm;
    record("drop %s frames=%u\n", label(s->direction), s->frames);
    if (scenario("rec-race")) {
        char dest[4096];
        int len = snprintf(dest, sizeof dest, "%s/take.raw", getenv("AE7_ROOT"));
        assert(len > 0 && (size_t)len < sizeof dest);
        FILE *racer = fopen(dest, "wx");
        assert(racer && fputs("racing writer", racer) >= 0 && !fclose(racer));
    }
    return scenario("multiple-errors") || scenario("period-cleanup") ? -EIO : 0;
}
