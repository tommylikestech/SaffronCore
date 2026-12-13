cmake_minimum_required(VERSION 3.25)
project(SaffronCoreGreeterRecovery LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_AUTOMOC ON)
find_package(Qt6 6.8 REQUIRED COMPONENTS Core)
find_package(PkgConfig REQUIRED)
pkg_check_modules(JOURNAL REQUIRED IMPORTED_TARGET libsystemd)
# Build only the existing unprivileged launcher. No PAM/daemon/auth source is linked.
file(WRITE "${CMAKE_CURRENT_BINARY_DIR}/Constants.h" "#define LOG_FILE \"/var/log/sddm.log\"\n")
add_executable(sddm-helper-start-wayland
 src/helper/HelperStartWayland.cpp src/helper/waylandhelper.cpp
 src/helper/waylandsocketwatcher.cpp src/common/SignalHandler.cpp)
target_include_directories(sddm-helper-start-wayland PRIVATE
 src/common src/auth "${CMAKE_CURRENT_BINARY_DIR}")
target_compile_definitions(sddm-helper-start-wayland PRIVATE HAVE_JOURNALD)
target_link_libraries(sddm-helper-start-wayland PRIVATE Qt6::Core PkgConfig::JOURNAL)
