// Linux test device for the CLI subprocess. Keep libasound and its descriptor
// polling real. Each control handle is a pipe carrying kernel-format events.
#define _GNU_SOURCE
#include <assert.h>
#include <dirent.h>
#include <dlfcn.h>
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <signal.h>
#include <sound/asound.h>
#include <sound/tlv.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

static bool scenario(const char *name) {
    const char *mode = getenv("AE7_CASE");
    return mode && !strcmp(mode, name);
}

static int fail(int code) {
    errno = code;
    return -1;
}

static void record(const char *format, ...) {
    FILE *log = fopen(getenv("AE7_LOG"), "a");
    if (!log) abort();
    va_list ap;
    va_start(ap, format);
    if (vfprintf(log, format, ap) < 0 || fclose(log)) abort();
    va_end(ap);
}

static const char *redirect(const char *path, char *buffer) {
    const char *root = getenv("AE7_ROOT");
    if (strncmp(path, "/sys/", 5)) return path;
    if (!root || snprintf(buffer, PATH_MAX, "%s%s", root, path) >= PATH_MAX)
        abort();
    return buffer;
}

DIR *opendir(const char *path) {
    DIR *(*original)(const char *) = dlsym(RTLD_NEXT, "opendir");
    char buffer[PATH_MAX];
    return original(redirect(path, buffer));
}

struct control {
    const char *name;
    int type;
    unsigned count;
    long max;
    long values[6];
    const char *labels[3];
    int owner;
};

enum { OUTPUT, AUTO_DETECT, JACK, INPUT, LAYOUT, GAIN, MASTER, MUTE, BOOST, FRONT,
       FRONT_SWITCH, SURROUND, SURROUND_SWITCH, CENTER, CENTER_SWITCH, LFE, LFE_SWITCH, PRESET,
       EQ_SWITCH, OUTFX, WEDGE, IEC_STATUS, EQ_FIRST, EQ_LAST = EQ_FIRST + 9, SPATIAL,
       CAPTURE, CAPTURE_SWITCH, OTHER_MASTER, MONITOR, MONITOR_SWITCH, IEC_SWITCH, INFX,
       PLAY_MAP, CAPTURE_MAP, FILTER, CRYSTAL, DIALOG, SMART, XBASS, CRYSTAL_AMOUNT, XBASS_CROSS = CRYSTAL_AMOUNT + 5,
       VOICE = XBASS_CROSS + 2, FOCUS, RANGE_FRONT = FOCUS + 4, RANGE_REAR, BASS, CROSSOVER,
       IEC_MASK, IEC_MIRROR, IEC_MAP };
static struct control controls[] = {
    [OUTPUT] = {"Output Select", SNDRV_CTL_ELEM_TYPE_ENUMERATED, 1, 1,
                {0}, {"Speakers", "Headphone"}, 0},
    [AUTO_DETECT] = {"HP/Speaker Auto Detect Playback Switch",
                     SNDRV_CTL_ELEM_TYPE_BOOLEAN, 1, 1, {1}, {}, 0},
    [JACK] = {"Headphone Jack", SNDRV_CTL_ELEM_TYPE_BOOLEAN, 1, 1, {0}, {}, 0},
    {"Input Source", SNDRV_CTL_ELEM_TYPE_ENUMERATED, 1, 1,
     {0}, {"Microphone", "Line In"}, 0},
    {"Surround Channel Config", SNDRV_CTL_ELEM_TYPE_ENUMERATED, 1, 1,
     {0}, {"2.0", "5.1"}, 0},
    {"AE-5: Headphone Gain", SNDRV_CTL_ELEM_TYPE_ENUMERATED, 1, 2,
     {0}, {"Low", "Normal", "High"}, 0},
    {"Master Playback Volume", SNDRV_CTL_ELEM_TYPE_INTEGER, 2, 100, {20, 21}, {}, 0},
    {"Master Playback Switch", SNDRV_CTL_ELEM_TYPE_BOOLEAN, 2, 1, {1, 1}, {}, 0},
    {"Mic Boost Capture Switch", SNDRV_CTL_ELEM_TYPE_ENUMERATED, 1, 2,
     {0}, {"0 dB", "10 dB", "20 dB"}, 0},
    [FRONT] = {"Front Playback Volume", SNDRV_CTL_ELEM_TYPE_INTEGER, 2, 99, {40, 42}, {}, 0},
    [FRONT_SWITCH] = {"Front Playback Switch", SNDRV_CTL_ELEM_TYPE_BOOLEAN, 2, 1, {1, 1}, {}, 0},
    [SURROUND] = {"Surround Playback Volume", SNDRV_CTL_ELEM_TYPE_INTEGER, 2, 99, {40, 42}, {}, 0},
    [SURROUND_SWITCH] = {"Surround Playback Switch", SNDRV_CTL_ELEM_TYPE_BOOLEAN, 2, 1, {1, 1}, {}, 0},
    [CENTER] = {"Center Playback Volume", SNDRV_CTL_ELEM_TYPE_INTEGER, 1, 99, {40}, {}, 0},
    [CENTER_SWITCH] = {"Center Playback Switch", SNDRV_CTL_ELEM_TYPE_BOOLEAN, 1, 1, {1}, {}, 0},
    [LFE] = {"LFE Playback Volume", SNDRV_CTL_ELEM_TYPE_INTEGER, 1, 99, {40}, {}, 0},
    [LFE_SWITCH] = {"LFE Playback Switch", SNDRV_CTL_ELEM_TYPE_BOOLEAN, 1, 1, {1}, {}, 0},
    [PRESET] = {"FX: Equalizer Preset Switch", SNDRV_CTL_ELEM_TYPE_ENUMERATED, 1, 1,
                {0}, {"Flat", "Jazz"}, 0},
    {"FX: Equalizer Playback Switch", SNDRV_CTL_ELEM_TYPE_BOOLEAN, 1, 1, {1}, {}, 0},
    {"Enable OutFX Playback Switch", SNDRV_CTL_ELEM_TYPE_BOOLEAN, 1, 1, {0}, {}, 0},
    {"Wedge Angle Capture Volume", SNDRV_CTL_ELEM_TYPE_INTEGER, 1, 180, {10}, {}, 0},
    {"IEC958 Playback Default", SNDRV_CTL_ELEM_TYPE_IEC958, 1, 0, {0}, {}, 0},
#define EQ(n) {"EQ Band" #n " Playback Volume", SNDRV_CTL_ELEM_TYPE_INTEGER, 1, 48, {24}, {}, 0}
    EQ(0), EQ(1), EQ(2), EQ(3), EQ(4), EQ(5), EQ(6), EQ(7), EQ(8), EQ(9),
#undef EQ
    {"FX: Surround Playback Switch", SNDRV_CTL_ELEM_TYPE_BOOLEAN, 1, 1, {0}, {}, 0},
    // Extra controls for transactions. Keep the original status fixture intact.
    [CAPTURE] = {"Capture Volume", SNDRV_CTL_ELEM_TYPE_INTEGER, 2, 99, {15, 16}, {}, 0},
    {"Capture Switch", SNDRV_CTL_ELEM_TYPE_BOOLEAN, 2, 1, {1, 1}, {}, 0},
    {"Master Playback Volume", SNDRV_CTL_ELEM_TYPE_INTEGER, 2, 100, {75, 76}, {}, 0},
    {"What U Hear Capture Volume", SNDRV_CTL_ELEM_TYPE_INTEGER, 2, 99, {20, 20}, {}, 0},
    {"What U Hear Capture Switch", SNDRV_CTL_ELEM_TYPE_BOOLEAN, 2, 1, {1, 1}, {}, 0},
    {"IEC958 Playback Switch", SNDRV_CTL_ELEM_TYPE_BOOLEAN, 1, 1, {1}, {}, 0},
    {"Enable InFX Capture Switch", SNDRV_CTL_ELEM_TYPE_BOOLEAN, 1, 1, {0}, {}, 0},
    [PLAY_MAP] = {"Playback Channel Map", SNDRV_CTL_ELEM_TYPE_INTEGER, 6, 36, {0}, {}, 0},
    {"Capture Channel Map", SNDRV_CTL_ELEM_TYPE_INTEGER, 2, 36, {0}, {}, 0},
    [FILTER] = {"AE-5: Sound Filter", SNDRV_CTL_ELEM_TYPE_ENUMERATED, 1, 2, {0},
                {"Slow Roll Off", "Minimum Phase", "Fast Roll Off"}, 0},
#define OUTPUT_EFFECT(name) {"FX: " name " Playback Switch", SNDRV_CTL_ELEM_TYPE_BOOLEAN, 1, 1, {1}, {}, 0}
    OUTPUT_EFFECT("Crystalizer"), OUTPUT_EFFECT("Dialog Plus"),
    OUTPUT_EFFECT("Smart Volume"), OUTPUT_EFFECT("X-Bass"),
#undef OUTPUT_EFFECT
#define OUTPUT_LEVEL(name) {"FX: " name " Playback Volume", SNDRV_CTL_ELEM_TYPE_INTEGER, 1, 100, {50}, {}, 0}
    OUTPUT_LEVEL("Crystalizer"), OUTPUT_LEVEL("Dialog Plus"), OUTPUT_LEVEL("Surround"),
    OUTPUT_LEVEL("Smart Volume"), OUTPUT_LEVEL("X-Bass"), OUTPUT_LEVEL("X-Bass Crossover"),
#undef OUTPUT_LEVEL
    {"FX: Smart Volume Setting", SNDRV_CTL_ELEM_TYPE_ENUMERATED, 1, 2, {0}, {"Normal", "Loud", "Night"}, 0},
    [VOICE] = {"VoiceFX Capture Switch", SNDRV_CTL_ELEM_TYPE_ENUMERATED, 1, 1, {0}, {"Neutral", "Robot"}, 0},
    [FOCUS] = {"FX: Voice Focus Capture Switch", SNDRV_CTL_ELEM_TYPE_BOOLEAN, 1, 1, {1}, {}, 0},
    {"FX: Mic SVM Capture Switch", SNDRV_CTL_ELEM_TYPE_BOOLEAN, 1, 1, {1}, {}, 0},
    {"FX: Noise Reduction Capture Switch", SNDRV_CTL_ELEM_TYPE_BOOLEAN, 1, 1, {1}, {}, 0},
    {"SVM Level Capture Volume", SNDRV_CTL_ELEM_TYPE_INTEGER, 1, 100, {74}, {}, 0},
    [RANGE_FRONT] = {"Full-Range Front Speakers", SNDRV_CTL_ELEM_TYPE_BOOLEAN, 1, 1, {1}, {}, 0},
    {"Full-Range Rear Speakers", SNDRV_CTL_ELEM_TYPE_BOOLEAN, 1, 1, {1}, {}, 0},
    {"Bass Redirection", SNDRV_CTL_ELEM_TYPE_BOOLEAN, 1, 1, {0}, {}, 0},
    {"Bass Redirection Crossover", SNDRV_CTL_ELEM_TYPE_INTEGER, 1, 100, {8}, {}, 0},
    [IEC_MASK] = {"IEC958 Playback Con Mask", SNDRV_CTL_ELEM_TYPE_IEC958, 1, 0, {0}, {}, 0},
    [IEC_MIRROR] = {"IEC958 Default PCM Playback Switch", SNDRV_CTL_ELEM_TYPE_BOOLEAN, 1, 1, {0}, {}, 0},
    [IEC_MAP] = {"Playback Channel Map", SNDRV_CTL_ELEM_TYPE_INTEGER, 2, 36, {0}, {}, 0},
};
static struct snd_aes_iec958 status = {.status = {0, 0x12}};
#define COUNT(a) (sizeof(a) / sizeof((a)[0]))

static unsigned control_count(void) {
    return getenv("AE7_EXPANDED") && !strcmp(getenv("AE7_EXPANDED"), "1")
           ? COUNT(controls) : CAPTURE;
}

static bool renumbered;
static unsigned writes;

static struct snd_ctl_elem_id identity(unsigned i) {
    struct snd_ctl_elem_id id = {
        .numid = i + 1,
        .iface = i == JACK ? SNDRV_CTL_ELEM_IFACE_CARD : SNDRV_CTL_ELEM_IFACE_MIXER,
    };
    if (renumbered && i == OUTPUT) id.numid = INPUT + 1;
    if (renumbered && i == INPUT) id.numid = OUTPUT + 1;
    strcpy((char *)id.name, controls[i].name);
    if (i == PLAY_MAP || i == CAPTURE_MAP) id.iface = SNDRV_CTL_ELEM_IFACE_PCM;
    if (i == IEC_MAP) {
        id.iface = SNDRV_CTL_ELEM_IFACE_PCM;
        id.device = 1;
    }
    if (i == IEC_STATUS && scenario("opt-device")) id.device = 1;
    if (i == OTHER_MASTER && !scenario("duplicate")) id.index = 1;
    return id;
}

static struct control *lookup(struct snd_ctl_elem_id *id) {
    for (unsigned i = scenario("missing"); i < control_count(); i++) {
        struct snd_ctl_elem_id candidate = identity(i);
        if (id->numid ? id->numid == candidate.numid :
            id->iface == candidate.iface && id->index == candidate.index &&
            id->device == candidate.device && id->subdevice == candidate.subdevice &&
            !strcmp((char *)id->name, controls[i].name)) {
            *id = candidate;
            return &controls[i];
        }
    }
    return NULL;
}

struct handle {
    int fd;
    int events;
    int card;
    bool writable;
};
static struct handle handles[8];
static bool card_replaced;

int snd_ctl_close(void *ctl) {
    int (*original)(void *) = dlsym(RTLD_NEXT, "snd_ctl_close");
    bool writable = false;
    for (unsigned i = 0; i < COUNT(handles); i++)
        writable |= handles[i].fd && handles[i].writable;
    int result = original(ctl);
    return writable && (scenario("close-after-failure") || scenario("period-cleanup")) ? -EIO : result;
}

static bool level_case(void) {
    const char *name = getenv("AE7_CASE");
    return scenario("levels") || (name && !strncmp(name, "tlv-", 4));
}

static bool reviewed(void) {
    const char *name = getenv("AE7_CASE");
    if (!name || strncmp(name, "review-", 7)) return false;
    char path[PATH_MAX];
    if (snprintf(path, sizeof(path), "%s/reviewed", getenv("AE7_ROOT")) >= PATH_MAX)
        abort();
    return access(path, F_OK) == 0;
}

static int sound_open(const char *path, int flags) {
    int n;
    char extra;
    if (sscanf(path, "/dev/snd/controlC%d%c", &n, &extra) != 1) {
        record("pcm %s\n", path);
        return fail(EBUSY);
    }
    bool rw = (flags & O_ACCMODE) != O_RDONLY;
    record("%s %d\n", rw ? "rw" : "ro", n);
    if (scenario("denied")) return fail(EACCES);
    if (scenario("ctl-busy")) return fail(EBUSY);
    if (getenv("AE7_CASE") && !strncmp(getenv("AE7_CASE"), "marker", 6)) {
        controls[INPUT].values[0] = 1;
        controls[AUTO_DETECT].values[0] = scenario("marker-auto");
        controls[INFX].values[0] = scenario("marker-infx") || (rw && scenario("marker-changed"));
        controls[OUTFX].values[0] = scenario("marker-outfx");
        if (scenario("marker-infx-count")) controls[INFX].count = 2;
        if (scenario("marker-level-mute")) controls[CAPTURE].values[0] = 0;
        if (scenario("marker-muted")) controls[CAPTURE_SWITCH].values[1] = 0;
        if (scenario("marker-positive")) controls[CAPTURE].values[1] = 99;
    }
    if (getenv("AE7_CASE") && !strncmp(getenv("AE7_CASE"), "reference", 9))
        controls[OUTFX].values[0] = 1;
    controls[XBASS_CROSS].values[0] = 8;
    const char *test = getenv("AE7_CASE");
    if (test && !strncmp(test, "burst", 5)) {
        controls[IEC_MAP].values[0] = scenario("burst-swap") ? 4 : 3;
        controls[IEC_MAP].values[1] = scenario("burst-swap") ? 3 : 4;
        controls[IEC_SWITCH].values[0] = scenario("burst-on");
        controls[IEC_MIRROR].values[0] = scenario("burst-mirror");
        if (scenario("burst-non-audio")) status.status[0] = 2;
        if (scenario("burst-frequency")) status.status[3] = 3;
        status.subcode[146] = 0xa5;
        status.dig_subframe[3] = 0xcc;
    }
    if (test && (!strncmp(test, "opt-", 4) || scenario("review-iec"))) {
        if (!scenario("opt-unknown")) {
            controls[IEC_MAP].values[0] = scenario("opt-swap") ? 4 : 3;
            controls[IEC_MAP].values[1] = scenario("opt-swap") ? 3 : 4;
        }
        if (scenario("opt-off")) controls[IEC_SWITCH].values[0] = 0;
        if (scenario("opt-share") || (rw && scenario("opt-after-share")))
            controls[IEC_MIRROR].values[0] = 1;
        if (scenario("opt-non-audio") || (rw && scenario("opt-after-mode"))) status.status[0] = 2;
        if (scenario("opt-pro")) status.status[0] = 1;
        if (scenario("opt-emphasis")) status.status[0] = 8;
        if (scenario("opt-count")) controls[IEC_STATUS].count = 2;
        if (scenario("opt-mask")) controls[IEC_MASK].name = "Other mask";
    }
    if (test && !strncmp(test, "six", 3)) {
        for (unsigned i = 0; i < 6; ++i) controls[PLAY_MAP].values[i] = 3 + i;
        controls[AUTO_DETECT].values[0] = scenario("six-auto");
        controls[OUTPUT].values[0] = scenario("six-phones");
        controls[LAYOUT].values[0] = 1;
        controls[SURROUND].values[1] = 40;
        if (scenario("six-mixed")) controls[MUTE].values[1] = 0;
        if (scenario("six-mute")) controls[LFE_SWITCH].values[0] = 0;
    }
    if (test && (!strncmp(test, "slot", 4) || !strncmp(test, "after-slot", 10)
                 || scenario("review-xover") || scenario("review-fullrange") || scenario("review-lfe"))) {
        controls[SURROUND].values[1] = 40;
        unsigned count = scenario("slot-stereo") ? 2 : 6;
        if (!scenario("slot-missing"))
            for (unsigned i = 0; i < count; ++i) controls[PLAY_MAP].values[i] = 3 + i;
        if (scenario("slot-swapped")) {
            controls[PLAY_MAP].values[0] = 4;
            controls[PLAY_MAP].values[1] = 3;
        }
        if (scenario("slot-center")) {
            controls[PLAY_MAP].values[4] = 8;
            controls[PLAY_MAP].values[5] = 7;
        }
        if (scenario("slot-side")) controls[PLAY_MAP].values[2] = 9;
        if (scenario("slot-extra")) controls[PLAY_MAP].count = 5;
        if (scenario("slot-cache") || scenario("slot-active-cache")) controls[XBASS_CROSS].values[0] = 12;
        if (scenario("slot-disable-fail")) controls[XBASS_CROSS].values[0] = 12;
        if (scenario("slot-active-cache") || scenario("slot-good-active") || scenario("slot-disable-fail")) {
            controls[LAYOUT].values[0] = 1;
            controls[BASS].values[0] = 1;
        }
        if (scenario("slot-hot")) controls[LFE].values[0] = 99;
        if (scenario("slot-muted")) controls[LFE_SWITCH].values[0] = 0;
        if (scenario("slot-scale")) controls[CROSSOVER].max = 120;
        if (scenario("slot-count")) controls[RANGE_REAR].count = 2;
    }
    if (scenario("rec-line")) controls[INPUT].values[0] = 1;
    if (scenario("rec-muted-monitor")) controls[MONITOR_SWITCH].values[1] = 0;
    if (scenario("rec-muted")) controls[CAPTURE_SWITCH].values[0] = 0;
    if (scenario("rec-voice") || scenario("focus-disable-fail")) controls[INFX].values[0] = 1;
    if (scenario("invalid-switch")) {
        controls[MUTE].values[1] = -1;
        controls[FOCUS].values[0] = 2;
        controls[OUTFX].values[0] = 2;
    }
    if (scenario("focus-off")) controls[FOCUS].values[0] = 0;
    if (scenario("focus-good") || scenario("review-wedge")) controls[WEDGE].values[0] = 30;
    if (scenario("trial-paired")) controls[CRYSTAL].count = 2;
    if (scenario("trial-scale")) controls[CRYSTAL_AMOUNT].max = 200;
    if (scenario("trial-other-band")) controls[EQ_LAST].max = 60;
    if (scenario("eq-jazz")) controls[PRESET].values[0] = 1;
    if (scenario("eq-custom")) controls[EQ_LAST].values[0] = 25;
    // Filter-cache test supplies the independent Fast baseline to the CLI.
    // The CA0132 readback here remains the zero-initialized Slow entry.
    if (scenario("filter-cache")) controls[FILTER].values[0] = 0;
    if (scenario("reference-check") && rw) assert(getenv("AE7_PREPARED"));
    if (scenario("reference-master")) controls[MASTER].values[0] = 99;
    if (scenario("reference-return") || scenario("review-return") || scenario("reference-surround")) {
        controls[LAYOUT].values[0] = 1;
        if (!scenario("reference-surround")) controls[SURROUND].values[1] = 40;
    }
    if (scenario("reference-return")) controls[CENTER].values[0] = 99;
    if (scenario("reference-muted")) controls[MUTE].values[1] = 0;
    if (scenario("reference-unequal")) controls[FRONT_SWITCH].values[1] = 0;
    if (scenario("stereo-map") || scenario("swapped-map") ||
        (getenv("AE7_FIXTURE_DRY") && !scenario("dry-no-map"))) {
        controls[PLAY_MAP].values[0] = scenario("swapped-map") ? 4 : 3;
        controls[PLAY_MAP].values[1] = scenario("swapped-map") ? 3 : 4;
    }
    if (scenario("after-map-drop") || scenario("after-map-swap")) {
        controls[PLAY_MAP].values[0] = 3;
        controls[PLAY_MAP].values[1] = 4;
    }
    if (scenario("after-capture-map")) {
        controls[CAPTURE_MAP].values[0] = 3;
        controls[CAPTURE_MAP].values[1] = 4;
    }
    if (scenario("map-count")) controls[PLAY_MAP].count = 1;
    if (scenario("wrong-count")) controls[FRONT].count = 1;
    if (scenario("missing-capture")) controls[CAPTURE].name = "Unrelated Volume";
    if (rw && getenv("AE7_CONFIGURED")) {
        if (scenario("after-map-drop")) {
            controls[PLAY_MAP].values[0] = 0;
            controls[PLAY_MAP].values[1] = 0;
        }
        if (scenario("after-map-swap")) {
            controls[PLAY_MAP].values[0] = 4;
            controls[PLAY_MAP].values[1] = 3;
        }
        if (scenario("after-map-appears")) {
            controls[PLAY_MAP].values[0] = 3;
            controls[PLAY_MAP].values[1] = 4;
        }
        if (scenario("after-capture-map")) {
            controls[CAPTURE_MAP].values[0] = 4;
            controls[CAPTURE_MAP].values[1] = 3;
        }
        if (scenario("after-slot-xover")) controls[CROSSOVER].values[0]++;
        if (scenario("after-slot-mute")) controls[CENTER_SWITCH].values[0] = 0;
        if (scenario("after-capture")) controls[CAPTURE].values[1]++;
        if (scenario("after-capture-voice")) controls[VOICE].values[0] = 1;
        if (scenario("after-level")) controls[FRONT].values[0]++;
        if (scenario("after-source")) controls[INPUT].values[0] = 1;
        if (scenario("after-output")) controls[OUTPUT].values[0] = 1;
        if (scenario("after-monitor")) controls[MONITOR_SWITCH].values[0] = 0;
    }
    if (rw && scenario("capture-change")) controls[CAPTURE].values[0] = 99;
    if (scenario("step")) controls[MASTER].values[1] = 22;
    if (scenario("reordered") || scenario("reordered-low")) {
        controls[GAIN].labels[0] = "High";
        controls[GAIN].labels[2] = "Low";
        controls[GAIN].values[0] = scenario("reordered-low") ? 2 : 0;
    }
    if (scenario("positive-front")) controls[FRONT].values[1] = 99;
    if (level_case()) {
        controls[MASTER].max = 99;
        controls[MASTER].values[0] = scenario("tlv-outlier") ? 120 : 99;
        controls[MASTER].values[1] = 85;
        controls[FRONT].values[0] = 99;
        controls[FRONT].values[1] = 90;
        controls[CENTER].values[0] = 0;
    }
    if (scenario("type")) controls[OUTPUT].type = SNDRV_CTL_ELEM_TYPE_BOOLEAN;
    if (scenario("high") || scenario("high-headphones") || scenario("high-auto")) {
        controls[GAIN].values[0] = 2;
        controls[AUTO_DETECT].values[0] = scenario("high-auto");
        controls[OUTPUT].values[0] = scenario("high-headphones");
    }
    if (scenario("boosted") || scenario("boosted-mic")) {
        controls[INPUT].values[0] = scenario("boosted");
        controls[BOOST].values[0] = 1;
    }
    if (scenario("multichannel-change")) {
        controls[LAYOUT].values[0] = 1;
        if (rw) controls[CENTER].values[0] = 95;
    }
    if (rw && scenario("lfe-change")) controls[LFE_SWITCH].values[0] = 0;
    if (rw && scenario("front-switch-change")) controls[FRONT_SWITCH].values[1] = 0;
    if (rw && scenario("front-change")) controls[FRONT].values[1] = 99;
    if (rw && scenario("preset-change")) controls[PRESET].values[0] = 1;
    if (rw && scenario("conflict")) controls[AUTO_DETECT].values[0] = 0;
    for (unsigned i = 0; i < COUNT(handles); i++) {
        if (handles[i].fd) continue;
        int pipefd[2];
        if (pipe2(pipefd, O_CLOEXEC | (flags & O_NONBLOCK))) return -1;
        handles[i] = (struct handle){pipefd[0], pipefd[1], n, rw};
        return pipefd[0];
    }
    return fail(EMFILE);
}

int open(const char *path, int flags, ...) {
    if (!strncmp(path, "/dev/snd/", 9)) return sound_open(path, flags);
    if (!strncmp(path, "/dev/aloadC", 11)) return fail(ENOENT);
    va_list ap;
    va_start(ap, flags);
    mode_t mode = __OPEN_NEEDS_MODE(flags) ? va_arg(ap, mode_t) : 0;
    va_end(ap);
    char buffer[PATH_MAX];
    return syscall(SYS_openat, AT_FDCWD, redirect(path, buffer), flags, mode);
}

int open64(const char *, int, ...) __attribute__((alias("open")));
int __open_2(const char *path, int flags) { return open(path, flags); }

// Simulate inconsistent bytes on review or after negotiation. Only the
// synthetic file's final right sample or plan whitespace differs. The
// reviewed sign-extension fault would vanish in a wrapping left shift.
ssize_t pread(int fd, void *buf, size_t len, off_t offset) {
    static ssize_t (*read_at)(int, void *, size_t, off_t);
    if (!read_at) read_at = dlsym(RTLD_NEXT, "pread");
    assert(read_at);
    ssize_t n = read_at(fd, buf, len, offset);
    bool graph = scenario("after-graph");
    bool late = (graph || scenario("after-body")) && getenv("AE7_CONFIGURED");
    if (n <= 0 || !(late || scenario("program-edit16") || scenario("program-edit32") ||
                    scenario("program-s24-alias"))) return n;
    char path[PATH_MAX];
    struct stat original, current;
    assert(snprintf(path, sizeof path, "%s/edited.raw%s", getenv("AE7_ROOT"), graph ? ".plan" : "") < PATH_MAX);
    if (stat(path, &original) || fstat(fd, &current) ||
        current.st_dev != original.st_dev || current.st_ino != original.st_ino) return n;
    static unsigned pass;
    if (!offset) ++pass;
    off_t target = current.st_size - (scenario("program-edit16") ? 2 :
                                      scenario("program-edit32") || scenario("after-body") ? 4 : 1);
    if ((late || pass == 2) && offset <= target && target - offset < n)
        ((unsigned char *)buf)[target - offset] ^= graph ? 3 : 1; // LF to TAB or one low bit
    return n;
}

// Inject filesystem failures only on the newly created fixture recording.
static int output_fd = -1;
static int export_dir = -1;
static bool partly_written;

int openat(int dir, const char *path, int flags, ...) {
    va_list ap;
    va_start(ap, flags);
    mode_t mode = __OPEN_NEEDS_MODE(flags) ? va_arg(ap, mode_t) : 0;
    va_end(ap);
    if (scenario("rec-exclusive") && !strcmp(path, "take.raw") && (flags & O_EXCL)) {
        int rival = syscall(SYS_openat, dir, path, flags, mode);
        assert(rival >= 0 && syscall(SYS_write, rival, "other", 5) == 5 && !syscall(SYS_close, rival));
    }
    int fd = syscall(SYS_openat, dir, path, flags, mode);
    if (fd >= 0 && (flags & O_CREAT) && (flags & O_EXCL) && !strcmp(path, "take.raw")) {
        output_fd = fd;
        if (scenario("export-short") || scenario("export-short-cancel")) {
            assert(dir != AT_FDCWD && (flags & O_NOFOLLOW) && mode == 0600);
            assert(fcntl(fd, F_GETFD) == FD_CLOEXEC);
        }
        if (scenario("export-dir") || scenario("export-dir-full")) export_dir = dir;
    }
    return fd;
}

ssize_t write(int fd, const void *data, size_t count) {
    if (fd == output_fd && scenario("rec-interrupt")) raise(SIGINT);
    if (fd == output_fd && (scenario("export-short") || scenario("export-short-cancel"))) {
        if (!partly_written) {
            assert(count > 7);
            count = 7;
            partly_written = true;
            if (scenario("export-short-cancel")) raise(SIGINT);
        } else {
            assert(scenario("export-short") && lseek(fd, 0, SEEK_CUR) == 7);
        }
    }
    if (fd == output_fd && (scenario("rec-full") || scenario("rec-both") || scenario("export-dir-full"))) {
        if (partly_written) return fail(ENOSPC);
        partly_written = true;
        if (count > 7) count = 7;
    }
    return syscall(SYS_write, fd, data, count);
}

int fsync(int fd) {
    if (fd == output_fd && scenario("rec-sync")) return fail(EIO);
    if (fd == output_fd && scenario("export-mode")) assert(!fchmod(fd, 0640));
    if (fd == output_fd && scenario("export-link"))
        assert(!link("private-marker/take.raw", "private-marker/linked.raw"));
    if (fd == output_fd && scenario("rec-replaced")) {
        char before[PATH_MAX], after[PATH_MAX];
        assert(snprintf(before, sizeof before, "%s/take.raw", getenv("AE7_ROOT")) < PATH_MAX);
        assert(snprintf(after, sizeof after, "%s/moved.raw", getenv("AE7_ROOT")) < PATH_MAX);
        assert(!rename(before, after));
        FILE *rival = fopen(before, "wx");
        assert(rival && fputs("other", rival) >= 0 && !fclose(rival));
    }
    return syscall(SYS_fsync, fd);
}

int close(int fd) {
    if (fd >= 0 && fd == export_dir) {
        export_dir = -1;
        if (syscall(SYS_close, fd)) return -1;
        return fail(EIO);
    }
    if (fd == output_fd) {
        output_fd = -1;
        int rc = syscall(SYS_close, fd);
        if (scenario("export-parent")) {
            assert(!renameat2(AT_FDCWD, "private-marker", AT_FDCWD, "moved", RENAME_NOREPLACE));
            assert(!mkdir("private-marker", 0700));
        }
        if (scenario("rec-close") || scenario("rec-both")) return fail(EIO);
        return rc;
    }
    for (unsigned i = 0; i < COUNT(handles); i++) {
        if (!handles[i].fd || handles[i].fd != fd) continue;
        if (handles[i].events >= 0) syscall(SYS_close, handles[i].events);
        handles[i].fd = 0;
        for (unsigned j = 0; j < COUNT(controls); j++)
            if (controls[j].owner == fd) controls[j].owner = 0;
    }
    return syscall(SYS_close, fd);
}

static unsigned info_queries;

__attribute__((destructor)) static void finish_audit(void) {
    if (scenario("export-short") || scenario("export-short-cancel")) assert(partly_written);
    if (getenv("AE7_CPU_QUANTUM")) record("info_queries %u\n", info_queries);
}

static int describe(struct snd_ctl_elem_info *info) {
    ++info_queries;
    struct control *c = lookup(&info->id);
    if (!c) return fail(ENOENT);
    info->type = c->type;
    info->count = c->count;
    info->access = c == &controls[JACK] || c == controls + IEC_MASK ? SNDRV_CTL_ELEM_ACCESS_READ :
                                         SNDRV_CTL_ELEM_ACCESS_READWRITE;
    if (c == controls + PLAY_MAP || c == controls + CAPTURE_MAP || c == controls + IEC_MAP)
        info->access = SNDRV_CTL_ELEM_ACCESS_READ | SNDRV_CTL_ELEM_ACCESS_VOLATILE;
    if (c->owner && !scenario("lost-lock"))
        info->access |= SNDRV_CTL_ELEM_ACCESS_LOCK | SNDRV_CTL_ELEM_ACCESS_OWNER;
    if ((level_case() || (control_count() > CAPTURE && !scenario("no-scale"))) &&
        (c == controls + MASTER || c == controls + FRONT || c == controls + CAPTURE ||
         c == controls + SURROUND || c == controls + CENTER || c == controls + LFE))
        info->access |= SNDRV_CTL_ELEM_ACCESS_TLV_READ;
    if (reviewed() && c == controls + FRONT && scenario("review-access"))
        info->access &= ~SNDRV_CTL_ELEM_ACCESS_WRITE;
    if (scenario("tlv-locked") && c == controls + FRONT)
        info->access |= SNDRV_CTL_ELEM_ACCESS_LOCK;
    if (scenario("burst-locked") && c == controls + IEC_STATUS)
        info->access |= SNDRV_CTL_ELEM_ACCESS_LOCK;
    if (c->type == SNDRV_CTL_ELEM_TYPE_ENUMERATED) {
        unsigned item = info->value.enumerated.item;
        if (item > c->max) return fail(EINVAL);
        info->value.enumerated.items = c->max + 1;
        strcpy(info->value.enumerated.name, c->labels[item]);
        // The first lookup returns the old number. Subsequent queries
        // must resolve the control by its stable tuple.
        if (c == &controls[OUTPUT] && scenario("enum-reused")) renumbered = true;
        if (c == &controls[OUTPUT] && item == 1) {
            if (scenario("enum-items")) ++info->value.enumerated.items;
            if (scenario("enum-type")) info->type = SNDRV_CTL_ELEM_TYPE_BOOLEAN;
            if (scenario("enum-count")) ++info->count;
            if (scenario("enum-access")) info->access &= ~SNDRV_CTL_ELEM_ACCESS_WRITE;
            if (c->owner && (scenario("choice-lost-owner") ||
                             (scenario("choice-after") && writes) ||
                             (scenario("choice-rollback") && writes >= 3)))
                info->access &= ~SNDRV_CTL_ELEM_ACCESS_OWNER;
            if (c->owner && scenario("choice-no-lock"))
                info->access &= ~(SNDRV_CTL_ELEM_ACCESS_LOCK | SNDRV_CTL_ELEM_ACCESS_OWNER);
        }
    } else {
        info->value.integer.min = c == controls + WEDGE ? 20 : strstr(c->name, "Crossover") ? 1 : 0;
        info->value.integer.max = c->max;
        info->value.integer.step = c == controls + MASTER && scenario("step") ? 2 : 1;
    }
    return 0;
}

// The real libasound resolves the name to a transient numid and interprets
// the Linux TLV. Never substitute a conversion function in this fixture.
static int scale(struct snd_ctl_tlv *tlv) {
    if (!tlv->numid || tlv->numid > COUNT(controls)) return fail(ENOENT);
    unsigned i = tlv->numid - 1;
    if (i == MASTER && scenario("tlv-error")) return fail(EIO);
    if (i == MASTER && scenario("tlv-gone")) return fail(ENODEV);
    if (i == MASTER && scenario("tlv-drift")) controls[i].max = 100;
    unsigned data[] = {SNDRV_CTL_TLVD_DB_SCALE_ITEM(-9000, 100, i == CENTER)};
    if (i == CAPTURE && scenario("marker-level-mute")) data[3] |= SNDRV_CTL_TLVD_DB_SCALE_MUTE;
    if (i == MASTER) data[2] = -9900;
    if (i == FRONT && controls[FRONT].owner && scenario("scale-under-lock")) data[2] = -8900;
    if (i == FRONT && reviewed() && scenario("review-scale")) data[2] = -8900;
    if (i == SURROUND) {
        data[2] = -405;
        data[3] = 10;
    }
    if (i == LFE && level_case()) data[0] = SNDRV_CTL_TLVT_CHMAP_FIXED;
    if (i == MASTER && scenario("tlv-invalid")) {
        data[0] = SNDRV_CTL_TLVT_DB_MINMAX;
        data[2] = 500;
        data[3] = 0;
    }
    if (tlv->length < sizeof(data)) return fail(ENOMEM);
    memcpy(tlv->tlv, data, sizeof(data));
    return 0;
}

static int value(struct handle *h, struct snd_ctl_elem_value *v, bool writing) {
    static struct control *first;
    static long saved[6];
    struct control *c = lookup(&v->id);
    if (!c) return fail(ENOENT);
    bool enumerated = c->type == SNDRV_CTL_ELEM_TYPE_ENUMERATED;
    if (!writing) {
        if (c == &controls[OUTPUT] && scenario("read-error")) return fail(EIO);
        if (c->type == SNDRV_CTL_ELEM_TYPE_IEC958) {
            if (control_count() == CAPTURE) {
                v->value.iec958 = (struct snd_aes_iec958){.status = {2, 138, 0, 1}};
            } else if (c == controls + IEC_MASK) {
                v->value.iec958 = (struct snd_aes_iec958){.status = {0x0f, 0xff}};
                if (scenario("burst-mask")) v->value.iec958.status[0] = 0x0d;
            } else {
                if (getenv("AE7_GUARD_DRIFT")) status.status[1] = 0x17;
                v->value.iec958 = status;
            }
            return 0;
        }
        if (enumerated)
            v->value.enumerated.item[0] = c == &controls[OUTPUT] && scenario("invalid")
                ? 99 : c->values[0];
        else
            memcpy(v->value.integer.value, c->values, c->count * sizeof(long));
        return 0;
    }
    if (c->type == SNDRV_CTL_ELEM_TYPE_IEC958) {
        assert(h->writable && c == controls + IEC_STATUS && c->owner == h->fd);
        assert(!controls[IEC_SWITCH].values[0] && controls[IEC_SWITCH].owner == h->fd);
        assert(controls[IEC_MIRROR].owner == h->fd && controls[IEC_MASK].owner == h->fd);
        struct snd_aes_iec958 expected = status;
        expected.status[0] ^= 2;
        assert(!memcmp(&v->value.iec958, &expected, sizeof expected));
        record("write %s=%02x:%02x\n", c->name, expected.status[0], expected.status[1]);
        if (expected.status[0] & 2) {
            assert(!getenv("AE7_PREPARED"));
            assert(!setenv("AE7_NONAUDIO", "1", 1));
        } else {
            if (scenario("burst-restore")) return fail(EIO);
            assert(!unsetenv("AE7_NONAUDIO"));
        }
        status = expected;
        if (scenario("burst-cache") && status.status[0]) return fail(EIO);
        return 0;
    }
    long *values = v->value.integer.value;
    long next = enumerated ? v->value.enumerated.item[0] : values[0];
    if ((scenario("plan") || scenario("six-mixed")) && c->count == 2)
        record("write %s=%ld,%ld\n", c->name, next, values[1]);
    else record("write %s=%ld\n", c->name, next);
    if (!h->writable || c == &controls[JACK]) return fail(EACCES);
    if (c->owner && c->owner != h->fd) return fail(EBUSY);
    if (scenario("slot-restore") && c == controls + CROSSOVER && next == 8) return fail(EIO);
    if (scenario("trial-restore") && c == controls + EQ_FIRST + 4 && next == 24) return fail(EIO);
    if (scenario("reference-restore") && c == controls + OUTFX && next) return fail(EIO);
    if (scenario("close-after-failure")) return fail(EIO);
    if (scenario("restore-gain") && (c == controls + OUTPUT || (c == controls + GAIN && !next)))
        return fail(EIO);
    if (++writes == 1) {
        first = c;
        memcpy(saved, c->values, sizeof(saved));
        if (scenario("ignored")) return 0;
    } else if (writes == 2 && (scenario("fail-second") || scenario("intervened") ||
                               scenario("focus-disable-fail") || scenario("slot-disable-fail"))) {
        if (scenario("intervened")) memcpy(first->values, saved, sizeof(saved));
        return fail(EIO);
    }
    for (unsigned i = 0; i < c->count; i++) {
        long proposed = i ? values[i] : next;
        if (proposed < 0 || proposed > c->max) return fail(EINVAL);
    }
    c->values[0] = next;
    if (c == controls + IEC_SWITCH && getenv("AE7_NONAUDIO")) {
        assert(c->owner == h->fd && getenv("AE7_PREPARED"));
        if (next) assert(!setenv("AE7_OPTICAL_ON", "1", 1));
        else {
            assert(getenv("AE7_CLOSED"));
            assert(!unsetenv("AE7_OPTICAL_ON"));
        }
    }
    if (c->count == 2) c->values[1] = values[1];
    if (scenario("trial") && c == controls + MUTE && next && controls[OUTPUT].values[0]) {
        assert(!controls[AUTO_DETECT].values[0] && controls[OUTFX].values[0]);
        assert(controls[SPATIAL].values[0] + controls[CRYSTAL].values[0] +
               controls[DIALOG].values[0] + controls[SMART].values[0] +
               controls[XBASS].values[0] + controls[EQ_SWITCH].values[0] == 1);
    }
    if (scenario("reference-check") && c == controls + MUTE && next && controls[OUTPUT].values[0]) {
        assert(!controls[AUTO_DETECT].values[0] && !controls[OUTFX].values[0]);
        assert(!setenv("AE7_UNMUTED", "yes", 1));
    }
    if (scenario("reference-drift") && c == controls + OUTPUT && next)
        controls[FRONT].values[1] = 99;
    if (scenario("reference-late") && c == controls + MUTE && next && controls[OUTPUT].values[0])
        return fail(EIO);
    if (writes == 1 && scenario("cancel-write")) raise(SIGINT);
    if (writes == 1 && scenario("card-replaced")) card_replaced = true;
    if (writes == 1 && scenario("front-drift")) controls[FRONT].values[1] = 99;
    if (writes == 2 && scenario("late-error")) return fail(EIO);
    return 0;
}

static int device_ioctl(struct handle *h, unsigned long request, void *arg) {
    int *number = arg;
    if (reviewed()) {
        if (scenario("review-label")) controls[GAIN].labels[1] = "Medium";
        if (scenario("review-level")) controls[FRONT].values[1] = 84;
        if (scenario("review-output")) controls[OUTPUT].values[0] = 1;
        if (scenario("review-preset")) controls[PRESET].values[0] = 1;
        if (scenario("review-return")) controls[SURROUND].values[1] = 99;
        if (scenario("review-band")) controls[EQ_LAST].values[0] = 21;
        if (scenario("review-amount")) controls[CRYSTAL_AMOUNT].values[0] = 62;
        if (scenario("review-filter")) controls[FILTER].values[0] = 2;
        if (scenario("review-xover")) controls[CROSSOVER].values[0] = 12;
        if (scenario("review-fullrange")) controls[RANGE_REAR].values[0] = 0;
        if (scenario("review-lfe")) controls[LFE_SWITCH].values[0] = 0;
        if (scenario("review-capture")) controls[CAPTURE].values[1] = 24;
        if (scenario("review-infx")) controls[INFX].values[0] = 1;
        if (scenario("review-voice")) controls[VOICE].values[0] = 1;
        if (scenario("review-source")) controls[INPUT].values[0] = 1;
        if (scenario("review-wedge")) controls[WEDGE].values[0] = 31;
        if (scenario("review-mirror")) controls[IEC_MIRROR].values[0] = 1;
        if (scenario("review-iec")) status.status[1] = 0x13;
    }
    switch (request) {
    case SNDRV_CTL_IOCTL_PVERSION:
        *number = SNDRV_CTL_VERSION;
        return 0;
    case SNDRV_CTL_IOCTL_CARD_INFO:
        *(struct snd_ctl_card_info *)arg = (struct snd_ctl_card_info){
            .card = h->card + scenario("swapped") + card_replaced, .id = "Creative",
            .driver = "HDA-Intel", .name = "HDA Creative",
        };
        return 0;
    case SNDRV_CTL_IOCTL_ELEM_LIST: {
        struct snd_ctl_elem_list *list = arg;
        unsigned start = scenario("missing");
        list->count = control_count() - start;
        list->used = 0;
        while (list->used < list->space && list->offset + list->used < list->count) {
            list->pids[list->used] = identity(start + list->offset + list->used);
            list->used++;
        }
        return 0;
    }
    case SNDRV_CTL_IOCTL_ELEM_INFO:
        return describe(arg);
    case SNDRV_CTL_IOCTL_TLV_READ:
        return scale(arg);
    case SNDRV_CTL_IOCTL_ELEM_READ:
    case SNDRV_CTL_IOCTL_ELEM_WRITE:
        return value(h, arg, request == SNDRV_CTL_IOCTL_ELEM_WRITE);
    case SNDRV_CTL_IOCTL_ELEM_LOCK:
    case SNDRV_CTL_IOCTL_ELEM_UNLOCK: {
        struct control *c = lookup(arg);
        if (!c) return fail(ENOENT);
        if (request == SNDRV_CTL_IOCTL_ELEM_LOCK) {
            if (scenario("plan") || scenario("reference-check")) record("lock %s\n", c->name);
            if (c->owner || scenario("locked")) return fail(EBUSY);
            c->owner = h->fd;
            if (scenario("cancel-lock")) raise(SIGTERM);
        } else {
            if (c->owner != h->fd) return fail(EPERM);
            c->owner = 0;
        }
        return 0;
    }
    case SNDRV_CTL_IOCTL_SUBSCRIBE_EVENTS:
        if (*number && scenario("slot-subscribe-map")) {
            controls[PLAY_MAP].values[0] = 4;
            controls[PLAY_MAP].values[1] = 3;
        }
        if (*number && scenario("opt-subscribe-map")) {
            controls[IEC_MAP].values[0] = 4;
            controls[IEC_MAP].values[1] = 3;
        }
        if (*number && scenario("disconnect")) {
            close(h->events);
            h->events = -1;
        } else if (*number && (scenario("event") || scenario("topology"))) {
            struct snd_ctl_event event = {.type = SNDRV_CTL_EVENT_ELEM};
            event.data.elem.id = identity(OUTPUT);
            event.data.elem.mask = scenario("topology") ? SNDRV_CTL_EVENT_MASK_ADD :
                                                         SNDRV_CTL_EVENT_MASK_VALUE;
            if (write(h->events, &event, sizeof(event)) != sizeof(event)) abort();
        }
        return 0;
    case SNDRV_CTL_IOCTL_PCM_PREFER_SUBDEVICE:
        return h->writable && *number == -1 ? 0 : fail(EINVAL);
    case SNDRV_CTL_IOCTL_PCM_NEXT_DEVICE:
        *number = *number >= 2 ? -1 : *number + 1;
        return 0;
    case SNDRV_CTL_IOCTL_PCM_INFO: {
        struct snd_pcm_info *info = arg;
        const char *names[] = {"CA0132 Analog", "CA0132 Digital", "CA0132 What U Hear"};
        if (info->device >= COUNT(names) ||
            (info->device == 1 && info->stream == SNDRV_PCM_STREAM_CAPTURE) ||
            (info->device == 2 && info->stream == SNDRV_PCM_STREAM_PLAYBACK))
            return fail(ENOENT);
        info->card = h->card;
        info->subdevices_count = 1;
        info->subdevices_avail = info->device == 2 ? 0 : 1;
        strcpy((char *)info->name, reviewed() && scenario("review-endpoint")
               ? "Other" : names[info->device]);
        strcpy((char *)info->id, names[info->device]);
        if (scenario("ep-wrong-card")) info->card++;
        if (scenario("ep-wrong-device")) info->device++;
        if (scenario("ep-wrong-subdevice")) info->subdevice++;
        if (scenario("ep-wrong-direction")) info->stream ^= 1;
        if (info->device == 0 && info->stream == SNDRV_PCM_STREAM_CAPTURE) {
            if (scenario("ep-multiple")) info->subdevices_count = 2;
            if (scenario("ep-absent")) info->subdevices_count = info->subdevices_avail = 0;
            if (scenario("ep-overcount")) info->subdevices_avail = 2;
        }
        return 0;
    }
    default:
        return fail(ENOTTY);
    }
}

int ioctl(int fd, unsigned long request, ...) {
    // Never forward ALSA requests, even if a different libasound build
    // bypasses the open wrappers. PCM streams belong to the separate fixture.
    if (_IOC_TYPE(request) == 'A') return fail(ENODEV);
    va_list ap;
    va_start(ap, request);
    void *arg = va_arg(ap, void *);
    va_end(ap);
    for (unsigned i = 0; i < COUNT(handles); i++)
        if (handles[i].fd && handles[i].fd == fd)
            return device_ioctl(&handles[i], request, arg);
    if (_IOC_TYPE(request) == 'U') return fail(ENODEV);
    return syscall(SYS_ioctl, fd, request, arg);
}
