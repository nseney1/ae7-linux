/* OS boundary used only with the linked receiver in a temporary tree. */
#define _GNU_SOURCE
#include <assert.h>
#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

static int expired, events = -1;
static unsigned reads, interruptions;

// The linked control double represents each event subscription with a pipe.
// Borrow the write end of the single control opened after configuration.
int pipe2(int fds[2], int flags) {
    int rc = syscall(SYS_pipe2, fds, flags);
    if (!rc && getenv("AE7_CONFIGURED") && getenv("AE7_FIXTURE_DRY") && getenv("AE7_CHECK_EVENT")) {
        assert(events < 0);
        events = fds[1];
    }
    return rc;
}

int clock_gettime(clockid_t id, struct timespec *t) {
    int rc = syscall(SYS_clock_gettime, id, t);
    if (!rc && expired && id == CLOCK_MONOTONIC) t->tv_sec += 15;
    return rc;
}

static int same_file(int fd, const char *path) {
    struct stat actual, wanted;
    assert(path && !fstat(fd, &actual) && !stat(path, &wanted));
    return actual.st_dev == wanted.st_dev && actual.st_ino == wanted.st_ino;
}

ssize_t pread(int fd, void *buf, size_t length, off_t offset) {
    if (!getenv("AE7_CONFIGURED") || !getenv("AE7_FIXTURE_DRY"))
        return syscall(SYS_pread64, fd, buf, length, offset);
    int body = same_file(fd, getenv("AE7_CHECK_BODY"));
    const char *what = body ? "source" : same_file(fd, getenv("AE7_CHECK_PLAN")) ? "plan" : NULL;
    if (!what) return syscall(SYS_pread64, fd, buf, length, offset);
    const char *split = getenv("AE7_CHECK_SPLIT");
    const char *fault = getenv("AE7_CHECK_FAULT");
    off_t start = strtol(getenv("AE7_CHECK_OFFSET"), NULL, 10);
    int selected = split && !strcmp(what, split);
    int last = selected && offset == start + 3;
    ssize_t n;
    if (selected && offset == start && interruptions < strtoul(getenv("AE7_CHECK_EINTR"), NULL, 10)) {
        ++interruptions;
        errno = EINTR;
        n = -1;
    } else if (last && !strcmp(fault, "io")) {
        errno = EIO;
        n = -1;
    } else if (last && !strcmp(fault, "eof")) {
        n = 0;
    } else {
        if (selected && offset == start && length > 3) length = 3;
        n = syscall(SYS_pread64, fd, buf, length, offset);
        if (last && n > 0 && !strcmp(fault, "change")) {
            ssize_t distance = body ? 4 : 1;
            assert(n >= distance);
            ((unsigned char *)buf)[n - distance] ^= body ? 1 : 3;
        }
    }
    int saved = errno;
    FILE *log = fopen(getenv("AE7_LOG"), "a");
    assert(log && fprintf(log, "read %s %ld %zd\n", what, (long)offset, n < 0 ? -saved : n) > 0);
    assert(!fclose(log));
    if (++reads == strtoul(getenv("AE7_CHECK_AT"), NULL, 10)) {
        if (getenv("AE7_CHECK_CANCEL")) raise(SIGINT);
        else if (getenv("AE7_CHECK_EVENT")) assert(events >= 0 && write(events, "x", 1) == 1);
        else expired = 1;
    }
    errno = saved;
    return n;
}
