/* OS faults for one analyzer process with a synthetic source. */
#define _GNU_SOURCE
#include <errno.h>
#include <signal.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>

static int source = -1;
static int closed;
static int interrupted;
static int resumed;

static int scenario(const char *name) {
    return !strcmp(getenv("ANALYSIS_FAULT"), name);
}

ssize_t pread(int fd, void *buf, size_t len, off_t offset) {
    source = fd;
    if (scenario("eintr") && !interrupted++) {
        errno = EINTR;
        return -1;
    }
    if (scenario("short") && offset == 3) resumed = 1;
    if (scenario("interrupt")) raise(SIGINT);
    if (scenario("io")) {
        errno = EIO;
        return -1;
    }
    if (scenario("short") || scenario("eof")) {
        if (!offset) len = 3;
        else if (scenario("eof")) return 0;
    }
    return syscall(SYS_pread64, fd, buf, len, offset);
}

/* A successful case must actually have taken the injected boundary. */
__attribute__((destructor)) static void check_resume(void) {
    if ((scenario("short") && !resumed) || (scenario("eintr") && interrupted < 2)) _exit(88);
}

int lstat(const char *path, struct stat *st) {
    int rc = syscall(SYS_lstat, path, st);
    if (!rc && source >= 0 && scenario("path")) ++st->st_ino;
    return rc;
}

int fstat(int fd, struct stat *st) {
    int rc = syscall(SYS_fstat, fd, st);
    if (!rc && fd == source) {
        if (scenario("swap")) ++st->st_ino;
        if (scenario("size")) ++st->st_size;
    }
    return rc;
}

int close(int fd) {
    if (source == fd) closed = 1;
    int rc = syscall(SYS_close, fd);
    if (!rc && source == fd && scenario("close")) {
        errno = EIO;
        return -1;
    }
    return rc;
}

ssize_t read(int fd, void *buf, size_t len) {
    static int checks;
    if (closed && len == 128 && scenario("calculation") && ++checks == 2) raise(SIGINT);
    if (len == 128 && scenario("adaptive") && ++checks == 41) raise(SIGINT);
    if (len == 128 && scenario("batch") && ++checks == 3) {
        /* Interrupt the owner just after its second pre-dispatch check.
           It must observe the pending signal after joining this group. */
        ssize_t n = syscall(SYS_read, fd, buf, len);
        int saved = errno;
        raise(SIGINT);
        errno = saved;
        return n;
    }
    return syscall(SYS_read, fd, buf, len);
}

ssize_t write(int fd, const void *buf, size_t len) {
    if (fd == STDOUT_FILENO && scenario("emit")) raise(SIGINT);
    return syscall(SYS_write, fd, buf, len);
}
