# Tag hashes this file and deps/package.xml; bump REFRESH for newer apt packages.
# Fast DDS >= 2.14.8 fixes malformed-packet crashes; the base has 2.14.7.
FROM ros:jazzy-ros-base-noble@sha256:5147d3ae250ce754afd399f6bfec15b33dd4e473ca357e30432a3182031bfad6

ARG REFRESH=2026-12-27
ARG DEBIAN_FRONTEND=noninteractive
COPY deps/package.xml /tmp/ros-ci-deps/package.xml
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      build-essential cargo-1.97 rustc-1.97 rustfmt-1.97 rust-1.97-clippy ccache g++-14 gcc-14 python3-colcon-common-extensions python3-venv \
 && rosdep update --rosdistro jazzy \
 && rosdep install --from-paths /tmp/ros-ci-deps --rosdistro jazzy -y \
 && apt-get install -y --no-install-recommends --only-upgrade \
      ros-jazzy-fastrtps ros-jazzy-fastcdr ros-jazzy-rmw-fastrtps-cpp ros-jazzy-rmw-fastrtps-shared-cpp \
 && dpkg --compare-versions "$(dpkg-query -W -f='${Version}' ros-jazzy-fastrtps)" ge 2.14.8 \
 && python3 -m venv /opt/mcb-tools \
 && /opt/mcb-tools/bin/pip install --no-cache-dir scons==4.11.1 pyelftools==0.32 Jinja2==3.1.6 \
 && apt-get clean && rm -rf /var/lib/apt/lists/* /root/.ros/rosdep /tmp/ros-ci-deps
