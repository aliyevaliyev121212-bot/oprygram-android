#!/usr/bin/env python3
"""
Clean, idempotent rebranding script: OwpenGram Android Client -> OpryGram.

Usage:
  python3 scripts/rebrand_oprygram.py <owpengram_source_dir>
"""
import os
import re
import sys
from pathlib import Path


APP_NAME = os.environ.get("OPRYGRAM_APP_NAME", "OpryGram")
APP_PACKAGE = os.environ.get("OPRYGRAM_PACKAGE", "com.oprygram.messenger")
GITHUB_REPO = os.environ.get("OPRYGRAM_REPO", "aliyevaliyev121212-bot/oprygram-android")
SERVER_REPO = os.environ.get("OPRYGRAM_SERVER_REPO", "https://github.com/aliyevaliyev121212-bot/owpengram-server")
BUILD_NUM = os.environ.get("OPRYGRAM_BUILD", "0").strip() or "0"
ARM64_ONLY = os.environ.get("OPRYGRAM_ARM64_ONLY", "true").lower() == "true"
TG_API_ID = os.environ.get("TG_API_ID", "").strip()
TG_API_HASH = os.environ.get("TG_API_HASH", "").strip()
DEFAULT_SERVER_HOST = os.environ.get("DEFAULT_SERVER_HOST", "").strip()
DEFAULT_SERVER_PORT = os.environ.get("DEFAULT_SERVER_PORT", "").strip()


def patch_file(path: Path, fn) -> bool:
    if not path.is_file():
        print(f"[SKIP] Missing: {path}")
        return False
    original = path.read_text(encoding="utf-8")
    updated = fn(original)
    if updated != original:
        path.write_text(updated, encoding="utf-8")
        print(f"[OK] Patched: {path}")
        return True
    print(f"[NOOP] Unchanged: {path}")
    return False


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: rebrand_oprygram.py <source_dir>", file=sys.stderr)
        return 2

    root = Path(sys.argv[1]).resolve()
    if not (root / "TMessagesProj").is_dir():
        print(f"[ERR] {root} does not look like owpengram-android-client", file=sys.stderr)
        return 1

    # 1. gradle.properties: package name, build number, CI-friendly JVM flags
    def patch_gradle_props(text: str) -> str:
        text = re.sub(r"^APP_PACKAGE=.*$", f"APP_PACKAGE={APP_PACKAGE}", text, flags=re.M)
        text = re.sub(r"^OWPENGRAM_BUILD=.*$", f"OWPENGRAM_BUILD={BUILD_NUM}", text, flags=re.M)
        # Keep Gradle memory safe on GitHub Actions ubuntu-latest (16 GB RAM)
        text = re.sub(
            r"^org\.gradle\.jvmargs=.*$",
            "org.gradle.jvmargs=-Xmx5g -XX:MaxMetaspaceSize=1g -Dfile.encoding=UTF-8",
            text,
            flags=re.M,
        )
        return text

    patch_file(root / "gradle.properties", patch_gradle_props)

    # 2. Optional arm64-v8a-only ABI filter for faster free CI builds & smaller APK
    if ARM64_ONLY:
        def patch_standalone_gradle(text: str) -> str:
            return re.sub(
                r'abiFilters\s+"armeabi-v7a"\s*,\s*"arm64-v8a"\s*,\s*"x86"\s*,\s*"x86_64"',
                'abiFilters "arm64-v8a"',
                text,
            )

        patch_file(root / "TMessagesProj_AppStandalone" / "build.gradle", patch_standalone_gradle)

    # 3. Rebrand user-facing strings across all values*/strings.xml
    res_dir = root / "TMessagesProj" / "src" / "main" / "res"
    strings_patched = 0
    if res_dir.is_dir():
        for xml in sorted(res_dir.glob("values*/strings.xml")):
            original = xml.read_text(encoding="utf-8")
            updated = original
            updated = re.sub(
                r'(<string name="AppName">)[^<]*(</string>)',
                rf"\1{APP_NAME}\2",
                updated,
            )
            updated = re.sub(
                r'(<string name="AppNameBeta">)[^<]*(</string>)',
                rf"\1{APP_NAME} Beta\2",
                updated,
            )
            # Replace visible text mentions of OwpenGram (preserve XML names/URLs/packages)
            if xml.parent.name in ("values", "values-ru"):
                updated = re.sub(
                    r"(?<!com\.)(?<!org\.telegram\.)OwpenGram",
                    APP_NAME,
                    updated,
                )
            if updated != original:
                xml.write_text(updated, encoding="utf-8")
                strings_patched += 1
    print(f"[OK] Rebranded {strings_patched} strings.xml file(s) to {APP_NAME}")

    # 4. OwpengramUpdater.java: point update checks to this OpryGram repo
    def patch_updater(text: str) -> str:
        return text.replace(
            "https://api.github.com/repos/owpengram/owpengram-android-client/releases/latest",
            f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest",
        )

    patch_file(
        root / "TMessagesProj/src/main/java/org/telegram/owpengram/OwpengramUpdater.java",
        patch_updater,
    )

    # 5. OwpengramServers.java: rebrand server display name and repo link
    def patch_servers(text: str) -> str:
        text = text.replace(
            "https://github.com/owpengram/owpengram-server",
            SERVER_REPO,
        )
        text = text.replace(
            's.name               = "OwpenGram";',
            f's.name               = "{APP_NAME}";',
        )
        text = text.replace(
            's.description        = "This is a test OwpenGram server.";',
            f's.description        = "{APP_NAME} server";',
        )
        if DEFAULT_SERVER_HOST:
            text = re.sub(
                r'private static final String DEFAULT_HOST = "[^"]*";',
                f'private static final String DEFAULT_HOST = "{DEFAULT_SERVER_HOST}";',
                text,
            )
        if DEFAULT_SERVER_PORT.isdigit():
            text = re.sub(
                r"private static final int\s+DEFAULT_PORT = \d+;",
                f"private static final int    DEFAULT_PORT = {DEFAULT_SERVER_PORT};",
                text,
            )
        return text

    patch_file(
        root / "TMessagesProj/src/main/java/org/telegram/owpengram/OwpengramServers.java",
        patch_servers,
    )

    # 6. BuildVars.java: optional custom Telegram api_id/api_hash from secrets
    if TG_API_ID.isdigit() and TG_API_HASH:
        def patch_build_vars(text: str) -> str:
            text = re.sub(
                r"public static int APP_ID = \d+;",
                f"public static int APP_ID = {TG_API_ID};",
                text,
            )
            text = re.sub(
                r'public static String APP_HASH = "[^"]*";',
                f'public static String APP_HASH = "{TG_API_HASH}";',
                text,
            )
            return text

        patch_file(
            root / "TMessagesProj/src/main/java/org/telegram/messenger/BuildVars.java",
            patch_build_vars,
        )
    else:
        print("[INFO] Using upstream default APP_ID/APP_HASH (set TG_API_ID/TG_API_HASH secrets to customize).")

    print(f"[DONE] OpryGram rebrand complete: app={APP_NAME}, package={APP_PACKAGE}, arm64_only={ARM64_ONLY}, build={BUILD_NUM}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
