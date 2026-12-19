#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

static int read_pair(int fd, char buffer[static 3])
{
    for (size_t offset = 0; offset < 2;) {
        ssize_t count = read(fd, buffer + offset, 2 - offset);
        if (count < 0 && errno == EINTR)
            continue;
        if (count < 0) {
            perror("read");
            return -1;
        }
        if (count == 0) {
            fputs("read: expected two bytes\n", stderr);
            return -1;
        }
        offset += (size_t)count;
    }
    buffer[2] = '\0';
    return 0;
}

int main(int argc, char *argv[])
{
    if (argc != 2) {
        fputs("usage: fd-demo FILE\n", stderr);
        return EXIT_FAILURE;
    }

    int original = open(argv[1], O_RDONLY);
    if (original == -1) {
        perror("open");
        return EXIT_FAILURE;
    }
    int duplicate = dup(original);
    if (duplicate == -1) {
        perror("dup");
        close(original);
        return EXIT_FAILURE;
    }

    char first[3], second[3];
    int failed = read_pair(original, first) || read_pair(duplicate, second);
    close(duplicate);
    close(original);
    if (failed)
        return EXIT_FAILURE;

    printf("offset=shared original=%s duplicate=%s\n", first, second);
    return EXIT_SUCCESS;
}
