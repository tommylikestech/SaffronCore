// SPDX-License-Identifier: GPL-3.0-or-later
// SaffronCore Project, 2026. Unprivileged, persistent child-failure budget.
#pragma once
#include <QDir>
#include <QFile>
#include <QStandardPaths>
#include <QDebug>
#include <fcntl.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

class RecoveryBudget {
    int fd = -1;
    QByteArray boot;
    QList<qint64> failures;
    qint64 now() const {
        timespec value{};
        return clock_gettime(CLOCK_BOOTTIME, &value) == 0 ? value.tv_sec : -1;
    }
public:
    RecoveryBudget() {
        QFile id("/proc/sys/kernel/random/boot_id");
        if (!id.open(QIODevice::ReadOnly)) return;
        boot = id.readAll().trimmed();
        if (boot.size() != 36) return;
        const QString base = QStandardPaths::writableLocation(QStandardPaths::GenericCacheLocation);
        if (base.isEmpty() || !QDir().mkpath(base)) return;
        const QByteArray path = QFile::encodeName(base + "/saffroncore-greeter-failures");
        fd = ::open(path.constData(), O_RDWR | O_CREAT | O_NOFOLLOW | O_CLOEXEC, 0600);
        struct stat st{};
        if (fd < 0) return;
        if (fstat(fd, &st) != 0 || !S_ISREG(st.st_mode) || st.st_uid != getuid() ||
            (st.st_mode & 0077) || st.st_nlink != 1 || st.st_size > 512 ||
            flock(fd, LOCK_EX | LOCK_NB) != 0) {
            ::close(fd); fd = -1; return;
        }
        char buffer[513]{};
        const ssize_t size = ::read(fd, buffer, 512);
        if (size < 0) { ::close(fd); fd = -1; return; }
        const auto lines = QByteArray(buffer, size).split('\n');
        if (!lines.isEmpty() && lines[0] == boot) {
            for (int i = 1; i < lines.size(); ++i) {
                if (lines[i].isEmpty()) continue;
                bool ok = false;
                const qint64 stamp = lines[i].toLongLong(&ok);
                if (!ok || stamp < 0 || stamp > now()) {
                    ::close(fd); fd = -1; return;
                }
                if (now() - stamp < 60) failures.append(stamp);
            }
        }
    }
    ~RecoveryBudget() { if (fd >= 0) ::close(fd); }
    bool permitted() const { return fd >= 0 && now() >= 0 && failures.size() < 3; }
    void finish(bool failed) {
        if (fd < 0) return;
        if (failed) failures.append(now());
        else failures.clear();
        QByteArray data = boot + '\n';
        for (qint64 stamp : failures) data += QByteArray::number(stamp) + '\n';
        if (lseek(fd, 0, SEEK_SET) < 0 || ::write(fd, data.constData(), data.size()) != data.size() ||
            ftruncate(fd, data.size()) != 0 || fsync(fd) != 0)
            qCritical("Could not persist the greeter failure budget");
    }
};
