---
name: pyinstaller-packaging
description: Configure or diagnose PyInstaller Linux freezing, bundled shared libraries, host ABI requirements, and startup or relocation of a frozen Python application. Use for spec, bootloader, freeze lock, or target loader issues.
---

# PyInstaller packaging

Use the target project's normal build entry and frozen launcher. Inspect the target repository’s build instructions, spec, lock and delivery contract. No upload, deployment or rebuild is implied by an audit.

1. Identify the intended CPU architecture, oldest supported deployment image and driver requirements. When broadening compatibility, build in the oldest supported userland that can run the pinned toolchain. Check Python, the bootloader, and every packaged native extension, since a wheel tag covers only its own wheel.
2. Use the spec and final package checks to exclude host libraries, including glibc and its loader, `libgcc_s.so.1`, `libstdc++.so.6` and driver libraries such as `libcuda.so.1`. Check both source and destination names, including SONAME symlinks. Preserve private wheel dependencies. Keep the freeze lock as evidence of build inputs.
3. Use `readelf` on the shipped ELFs to check architecture, interpreter, dynamic dependencies, and required symbol versions in `.gnu.version_r`. Record glibc and C++ symbol requirements separately from the build host's versions. Resolve dependencies on the matching native target. Use the normal launcher from a relocated copy in the oldest claimed environment before reporting it as supported.

Hand off the complete frozen directory and identify the platform, build lock, measured ELF requirements, and startup evidence. Use the scope of evidence actually obtained when native validation is pending.

Distinguish import checks from frozen execution. In an authorized isolated copy relocate the bundle, start from another working directory and compare resources, stdout, stderr and exit status. Record the host ABI and loaded libraries. Missing target hardware stays open even after a fallback passes. CLI edits alone do not authorize a freeze.

For multi-carrier delivery (wheel, sdist, frozen onedir, directory-format engine SDK, or lightweight AppStore bundles), verify parity of arguments, stdout/stderr, exit codes, and output artifacts across carriers. Keep weights, download caches, raw media samples, local config examples, and host media tools (`ffmpeg`/`ffprobe`) out of lightweight application packages; record a SHA-256 deliverable manifest and verify target-architecture native startup before sign-off.
