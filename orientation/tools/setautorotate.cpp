// SPDX-FileCopyrightText: 2026 EVE 1470D Linux contributors
// SPDX-License-Identifier: GPL-3.0-or-later
//
// Set KScreen's per-output auto-rotation policy.
//
// Build (on the tablet):
//   sudo apt install build-essential pkg-config qt6-base-dev libkscreen-dev
//   g++ -std=c++20 -fPIC setautorotate.cpp -o setautorotate \
//       $(pkg-config --cflags --libs Qt6Gui KF6Screen)
//
// Usage (as the logged-in desktop user, with XDG_RUNTIME_DIR,
// DBUS_SESSION_BUS_ADDRESS and WAYLAND_DISPLAY set):
//   ./setautorotate tablet    # InTabletMode
//   ./setautorotate always
//   ./setautorotate never

#include <QGuiApplication>
#include <QDebug>
#include <KScreen/Config>
#include <KScreen/GetConfigOperation>
#include <KScreen/Output>
#include <KScreen/SetConfigOperation>

using namespace KScreen;

int main(int argc, char **argv)
{
    QGuiApplication app(argc, argv);
    const QString arg = argc > 1 ? QString::fromLatin1(argv[1]) : QStringLiteral("tablet");
    Output::AutoRotatePolicy policy = Output::AutoRotatePolicy::InTabletMode;
    if (arg == QStringLiteral("never"))
        policy = Output::AutoRotatePolicy::Never;
    else if (arg == QStringLiteral("always"))
        policy = Output::AutoRotatePolicy::Always;
    auto *get = new GetConfigOperation();
    QObject::connect(get, &ConfigOperation::finished, [&](ConfigOperation *op) {
        if (op->hasError()) {
            qWarning() << "get config error:" << op->errorString();
            app.exit(1);
            return;
        }
        ConfigPtr config = get->config();
        bool changed = false;
        for (const OutputPtr &output : config->outputs()) {
            if (!output->isConnected() || !output->isEnabled())
                continue;
            qInfo() << "output" << output->name()
                    << "old policy" << int(output->autoRotatePolicy())
                    << "rotation" << int(output->rotation());
            output->setAutoRotatePolicy(policy);
            changed = true;
        }
        if (!changed) {
            qWarning() << "no connected enabled output";
            app.exit(1);
            return;
        }
        auto *set = new SetConfigOperation(config);
        if (!set->exec()) {
            qWarning() << "set config error:" << set->errorString();
            app.exit(1);
            return;
        }
        qInfo() << "auto rotate policy applied:" << arg;
        app.exit(0);
    });
    return app.exec();
}
