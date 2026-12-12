#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/wait.h>
#include <unistd.h>

int main(void)
{
    int channel[2];
    if (pipe(channel) == -1) {
        perror("pipe");
        return EXIT_FAILURE;
    }
    pid_t child = fork();
    if (child == -1) {
        perror("fork");
        close(channel[0]);
        close(channel[1]);
        return EXIT_FAILURE;
    }
    if (child == 0) {
        close(channel[0]);
        if (channel[1] != STDOUT_FILENO) {
            if (dup2(channel[1], STDOUT_FILENO) == -1) {
                perror("dup2");
                _exit(126);
            }
            close(channel[1]);
        }
        execlp("sh", "sh", "-c", "printf hello", (char *)NULL);
        perror("execlp");
        _exit(127);
    }

    close(channel[1]);
    char message[6] = {0};
    size_t used = 0;
    int read_failed = 0;
    while (used < sizeof message - 1) {
        ssize_t count = read(channel[0], message + used, sizeof message - 1 - used);
        if (count < 0 && errno == EINTR)
            continue;
        if (count <= 0) {
            if (count < 0) {
                perror("read");
                read_failed = 1;
            }
            break;
        }
        used += (size_t)count;
    }
    close(channel[0]);

    int status;
    pid_t waited;
    do {
        waited = waitpid(child, &status, 0);
    } while (waited == -1 && errno == EINTR);
    if (waited == -1) {
        perror("waitpid");
        return EXIT_FAILURE;
    }
    if (WIFSIGNALED(status)) {
        fprintf(stderr, "child signal=%d\n", WTERMSIG(status));
        return EXIT_FAILURE;
    }
    if (!WIFEXITED(status))
        return EXIT_FAILURE;

    printf("pipe=%s status=%d\n", message, WEXITSTATUS(status));
    return !read_failed && used == sizeof message - 1 && WEXITSTATUS(status) == 0
        ? EXIT_SUCCESS : EXIT_FAILURE;
}
