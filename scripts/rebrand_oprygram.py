#!/usr/bin/env python3
"""
Clean, idempotent rebranding script: OwpenGram Android Client -> FocusGram.

Usage:
  python3 scripts/rebrand_oprygram.py <owpengram_source_dir>
"""
import os
import re
import sys
from pathlib import Path

APP_NAME = os.environ.get("OPRYGRAM_APP_NAME", "FocusGram")
APP_HANDLE = os.environ.get("OPRYGRAM_APP_HANDLE", "FocusGram").lstrip("@")
APP_PACKAGE = os.environ.get("OPRYGRAM_PACKAGE", "com.focusgram.messenger")
GITHUB_REPO = os.environ.get("OPRYGRAM_REPO", "aliyevaliyev121212-bot/oprygram-android")
SERVER_REPO = os.environ.get("OPRYGRAM_SERVER_REPO", "https://github.com/aliyevaliyev121212-bot/oprygram-server")
BUILD_NUM = os.environ.get("OPRYGRAM_BUILD", "0").strip() or "0"
ARM64_ONLY = os.environ.get("OPRYGRAM_ARM64_ONLY", "true").lower() == "true"
ICON_PATH = os.environ.get("OPRYGRAM_ICON", "").strip()
TG_API_ID = os.environ.get("TG_API_ID", "").strip()
TG_API_HASH = os.environ.get("TG_API_HASH", "").strip()
DEFAULT_SERVER_HOST = os.environ.get("DEFAULT_SERVER_HOST", "").strip()
DEFAULT_SERVER_PORT = os.environ.get("DEFAULT_SERVER_PORT", "").strip()

BG_HEX = "#060E1B"
BG_RGBA = (6, 14, 27, 255)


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


def make_round_icon(img):
    from PIL import Image, ImageDraw
    sq = img.convert("RGBA")
    scale = 4
    big = (sq.size[0] * scale, sq.size[1] * scale)
    mask_big = Image.new("L", big, 0)
    draw = ImageDraw.Draw(mask_big)
    draw.ellipse((0, 0, big[0] - 1, big[1] - 1), fill=255)
    mask = mask_big.resize(sq.size, Image.Resampling.LANCZOS)
    out = Image.new("RGBA", sq.size, (0, 0, 0, 0))
    out.paste(sq, (0, 0), mask)
    return out


def make_adaptive_foreground(src_img, size: int):
    from PIL import Image
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    inner = max(1, int(round(size * 0.72)))
    resized = src_img.convert("RGBA").resize((inner, inner), Image.Resampling.LANCZOS)
    offset = (size - inner) // 2
    canvas.paste(resized, (offset, offset), resized)
    return canvas


def save_image(img, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ext = path.suffix.lower()
    if ext == ".webp":
        img.save(path, format="WEBP", lossless=True, quality=100)
    else:
        img.save(path, format="PNG")


def replace_icons(root: Path, icon_file: Path) -> None:
    from PIL import Image

    if not icon_file.is_file():
        raise SystemExit(f"[ERR] Icon file not found: {icon_file}")

    base = Image.open(icon_file).convert("RGBA")
    w, h = base.size
    side = min(w, h)
    left = (w - side) // 2
    top = (h - side) // 2
    square = base.crop((left, top, left + side, top + side))
    circle = make_round_icon(square)

    legacy_sizes = {
        "mdpi": 48,
        "hdpi": 72,
        "xhdpi": 96,
        "xxhdpi": 144,
        "xxxhdpi": 192,
    }
    adaptive_sizes = {
        "mdpi": 108,
        "hdpi": 162,
        "xhdpi": 216,
        "xxhdpi": 324,
        "xxxhdpi": 432,
    }

    res_main = root / "TMessagesProj" / "src" / "main" / "res"
    res_sa = root / "TMessagesProj_AppStandalone" / "src" / "main" / "res"

    replaced = 0

    # Play Store & intro/server logo (circular)
    for target, sz in (
        (root / "TMessagesProj" / "src" / "main" / "ic_launcher-playstore.png", 512),
        (res_main / "drawable-nodpi" / "server_owpengram.png", 512),
    ):
        save_image(circle.resize((sz, sz), Image.Resampling.LANCZOS), target)
        replaced += 1

    # Density-specific launcher, round, drawer, and foreground icons (all circular)
    for density, sz in legacy_sizes.items():
        rd_d = circle.resize((sz, sz), Image.Resampling.LANCZOS)
        fg_d = make_adaptive_foreground(circle, adaptive_sizes[density])
        bg_d = Image.new("RGBA", (adaptive_sizes[density], adaptive_sizes[density]), BG_RGBA)

        for res_dir in (res_main, res_sa):
            mm = res_dir / f"mipmap-{density}"
            if mm.is_dir():
                for fname in (
                    "ic_launcher.webp", "ic_launcher.png",
                    "ic_launcher_sa.png",
                    "icon_2_launcher.png", "icon_3_launcher.png",
                    "icon_4_launcher.png", "icon_5_launcher.png", "icon_6_launcher.png",
                    "icon_2_launcher_sa.png", "icon_3_launcher_sa.png",
                    "icon_4_launcher_sa.png", "icon_5_launcher_sa.png", "icon_6_launcher_sa.png",
                ):
                    p = mm / fname
                    if p.exists():
                        save_image(rd_d, p)
                        replaced += 1
                for fname in (
                    "ic_launcher_round.webp", "ic_launcher_round.png",
                    "icon_2_launcher_round.png", "icon_3_launcher_round.png",
                    "icon_4_launcher_round.png", "icon_5_launcher_round.png", "icon_6_launcher_round.png",
                ):
                    p = mm / fname
                    if p.exists():
                        save_image(rd_d, p)
                        replaced += 1
                for fname in (
                    "ic_launcher_foreground.webp",
                    "icon_foreground.png", "icon_foreground_round.png", "icon_foreground_sa.png",
                    "icon_3_foreground.png", "icon_3_foreground_round.png", "icon_3_foreground_sa.png",
                    "icon_5_foreground.png", "icon_5_foreground_round.png", "icon_5_foreground_sa.png",
                    "icon_6_foreground.png", "icon_6_foreground_round.png", "icon_6_foreground_sa.png",
                ):
                    p = mm / fname
                    if p.exists():
                        save_image(fg_d, p)
                        replaced += 1
                for fname in ("icon_2_background_sa.png",):
                    p = mm / fname
                    if p.exists():
                        save_image(bg_d, p)
                        replaced += 1

        dr = res_main / f"drawable-{density}" / "ic_launcher_dr.webp"
        if dr.exists():
            save_image(rd_d, dr)
            replaced += 1

    # Adaptive icon backgrounds -> solid #060E1B matching FocusGram icon
    solid_xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<shape xmlns:android="http://schemas.android.com/apk/res/android">\n'
        f'    <solid android:color="{BG_HEX}" />\n'
        '</shape>\n'
    )
    for bg_name in (
        "icon_background.xml", "icon_background_round.xml", "icon_background_sa.xml",
        "icon_2_background.xml", "icon_2_background_round.xml",
        "icon_3_background.xml", "icon_3_background_round.xml", "icon_3_background_sa.xml",
        "icon_4_background.xml", "icon_4_background_round.xml", "icon_4_background_sa.xml",
        "icon_5_background.xml", "icon_5_background_round.xml", "icon_5_background_sa.xml",
        "icon_6_background.xml", "icon_6_background_round.xml", "icon_6_background_sa.xml",
    ):
        p = res_main / "drawable" / bg_name
        if p.exists():
            p.write_text(solid_xml, encoding="utf-8")
            replaced += 1

    bg_color_xml = res_main / "values" / "ic_launcher_background.xml"
    if bg_color_xml.is_file():
        bg_color_xml.write_text(
            '<?xml version="1.0" encoding="utf-8"?>\n'
            f'<resources>\n    <color name="ic_launcher_background">{BG_HEX}</color>\n</resources>\n',
            encoding="utf-8",
        )
        replaced += 1

    # Strip <monochrome> from adaptive launcher XMLs so Android themed-icon tint doesn't replace the logo
    for anydpi in (res_main / "mipmap-anydpi-v26", res_sa / "mipmap-anydpi-v26"):
        if anydpi.is_dir():
            for xml in sorted(anydpi.glob("*.xml")):
                txt = xml.read_text(encoding="utf-8")
                updated = re.sub(r"\s*<monochrome[^>]*/?>", "", txt)
                if updated != txt:
                    xml.write_text(updated, encoding="utf-8")
                    replaced += 1

    print(f"[OK] Applied FocusGram icon across {replaced} resource file(s)")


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
            updated = re.sub(r"@owpengram\b", f"@{APP_HANDLE}", updated, flags=re.I)
            updated = re.sub(r"@oprygram\b", f"@{APP_HANDLE}", updated, flags=re.I)
            updated = re.sub(
                r"(?<!com\.)(?<!org\.telegram\.)OwpenGram",
                APP_NAME,
                updated,
            )
            updated = re.sub(r"\bOpryGram\b", APP_NAME, updated)
            if updated != original:
                xml.write_text(updated, encoding="utf-8")
                strings_patched += 1
    print(f"[OK] Rebranded {strings_patched} strings.xml file(s) to {APP_NAME} (@{APP_HANDLE})")

    # 4. OwpengramUpdater.java: point update checks to this FocusGram repo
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
        text = text.replace("https://github.com/owpengram/owpengram-server", SERVER_REPO)
        text = text.replace('s.name               = "OwpenGram";', f's.name               = "{APP_NAME}";')
        text = text.replace('s.description        = "This is a test OwpenGram server.";', f's.description        = "{APP_NAME} (@{APP_HANDLE}) server";')
        text = text.replace('"OwpenGram"', f'"{APP_NAME}"')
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

    # 6. Folder / display strings in ChatAttachAlertDocumentLayout & Media/File helpers
    for rel_java in (
        "TMessagesProj/src/main/java/org/telegram/ui/Components/ChatAttachAlertDocumentLayout.java",
        "TMessagesProj/src/main/java/org/telegram/messenger/MediaController.java",
    ):
        patch_file(
            root / rel_java,
            lambda t: t.replace('"OwpenGram"', f'"{APP_NAME}"'),
        )

    # 7. BuildVars.java: optional custom Telegram api_id/api_hash from secrets
    if TG_API_ID.isdigit() and TG_API_HASH:
        def patch_build_vars(text: str) -> str:
            text = re.sub(r"public static int APP_ID = \d+;", f"public static int APP_ID = {TG_API_ID};", text)
            text = re.sub(r'public static String APP_HASH = "[^"]*";', f'public static String APP_HASH = "{TG_API_HASH}";', text)
            return text

        patch_file(
            root / "TMessagesProj/src/main/java/org/telegram/messenger/BuildVars.java",
            patch_build_vars,
        )
    else:
        print("[INFO] Using upstream default APP_ID/APP_HASH (set TG_API_ID/TG_API_HASH secrets to customize).")

    # 8. Replace launcher icons, adaptive foreground/background, and welcome logo
    if ICON_PATH:
        replace_icons(root, Path(ICON_PATH).resolve())

    print(f"[DONE] FocusGram rebrand complete: app={APP_NAME}, handle=@{APP_HANDLE}, package={APP_PACKAGE}, arm64_only={ARM64_ONLY}, build={BUILD_NUM}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
