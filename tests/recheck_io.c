/* OS boundary used only with the linked receiver in a temporary tree. */
#define _GNU_SOURCE
#include <assert.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>

static int expired;
static unsigned reads;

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
    if (body && !offset && length > 3 && getenv("AE7_CHECK_SPLIT")) length = 3;
    ssize_t n = syscall(SYS_pread64, fd, buf, length, offset);
    if (n <= 0 || !what) return n;
    FILE *log = fopen(getenv("AE7_LOG"), "a");
    assert(log && fprintf(log, "read %s %ld %zd\n", what, (long)offset, n) > 0);
    assert(!fclose(log));
    if (++reads == strtoul(getenv("AE7_CHECK_AT"), NULL, 10)) {
        if (getenv("AE7_CHECK_CANCEL")) raise(SIGINT);
        else expired = 1;
    }
    return n;
}
