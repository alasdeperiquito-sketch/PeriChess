cmake_minimum_required(VERSION 3.20)
project(PeriChess VERSION 0.4.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

set(PERICHESS_SOURCE "${CMAKE_CURRENT_SOURCE_DIR}/src/main.cpp" CACHE FILEPATH "PeriChess engine source snapshot")
if(NOT EXISTS "${PERICHESS_SOURCE}")
  message(FATAL_ERROR "PeriChess source snapshot not found: ${PERICHESS_SOURCE}")
endif()

add_executable(perichess "${PERICHESS_SOURCE}")
target_compile_features(perichess PRIVATE cxx_std_20)

if(MSVC)
  target_compile_options(perichess PRIVATE /W4 /permissive-)
else()
  target_compile_options(perichess PRIVATE -Wall -Wextra -Wpedantic)
endif()

if(ANDROID)
  # Android 15+ devices may use 16 KiB memory pages.
  target_link_options(perichess PRIVATE "-Wl,-z,max-page-size=16384")
endif()
