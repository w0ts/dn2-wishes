# Wishes as an Audio Unit v2: free-audio/clap-wrapper around the plugin's CLAP (nih-plug has no AU).
# The CLAP (with its Helpers/dn2d) is embedded in Wishes.component/Contents/PlugIns/Wishes.clap, so the AU is self-contained.
# Built by ../package.sh: cmake -S au -B target/au -DDN2_CLAP=<path to Wishes.clap>.
cmake_minimum_required(VERSION 3.21)
set(CMAKE_OSX_DEPLOYMENT_TARGET 11.0 CACHE STRING "")
set(CMAKE_OSX_ARCHITECTURES arm64 CACHE STRING "")
set(WISHES_VERSION 0.1.0 CACHE STRING "")
# CMake's (and the bundle's) version is numbers only: a pre-release (2.0.0-rc1, 2.0.0-t1) gives its 2.0.0 (2026-12-23, the
# 2.0.0-rc1 run failed on "VERSION format invalid")
string(REGEX MATCH "^[0-9]+(\\.[0-9]+)*" WISHES_VERSION_NUM "${WISHES_VERSION}")
project(dn2_au VERSION ${WISHES_VERSION_NUM} LANGUAGES C CXX OBJC OBJCXX)

if (NOT DEFINED DN2_CLAP OR NOT EXISTS "${DN2_CLAP}")
    message(FATAL_ERROR "set DN2_CLAP to the built Wishes.clap bundle")
endif ()

set(CMAKE_CXX_STANDARD 17)
set(CLAP_WRAPPER_DOWNLOAD_DEPENDENCIES TRUE CACHE BOOL "")

include(FetchContent)
FetchContent_Declare(clap-wrapper
        GIT_REPOSITORY https://github.com/free-audio/clap-wrapper.git
        GIT_TAG c3a2531a5e66572b4246fc64271e2103d0de37bb)
FetchContent_MakeAvailable(clap-wrapper)

add_library(dn2_auv2 MODULE)
target_add_auv2_wrapper(
        TARGET dn2_auv2
        OUTPUT_NAME "Wishes"
        BUNDLE_IDENTIFIER "com.github.w0ts.dn2"
        BUNDLE_VERSION "${PROJECT_VERSION}"
        INSTRUMENT_TYPE "aumu"
        MANUFACTURER_NAME "w0ts"
        MANUFACTURER_CODE "W0ts"
        SUBTYPE_CODE "Dn2p"
        MACOS_EMBEDDED_CLAP_LOCATION "${DN2_CLAP}")
