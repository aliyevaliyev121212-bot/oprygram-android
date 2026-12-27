#!/usr/bin/env python3
"""
Clean, idempotent rebranding script: OwpenGram Android Client -> DamonGram.

Usage:
  python3 scripts/rebrand_oprygram.py <owpengram_source_dir>
"""
import os
import re
import sys
from pathlib import Path

APP_NAME = os.environ.get("OPRYGRAM_APP_NAME", "DamonGram")
APP_HANDLE = os.environ.get("OPRYGRAM_APP_HANDLE", "damongram_bot").lstrip("@")
APP_PACKAGE = os.environ.get("OPRYGRAM_PACKAGE", "com.damongram.messenger")
GITHUB_REPO = os.environ.get("OPRYGRAM_REPO", "aliyevaliyev121212-bot/oprygram-android")
SERVER_REPO = os.environ.get("OPRYGRAM_SERVER_REPO", "https://github.com/aliyevaliyev121212-bot/owpengram-server")
BUILD_NUM = os.environ.get("OPRYGRAM_BUILD", "0").strip() or "0"
ARM64_ONLY = os.environ.get("OPRYGRAM_ARM64_ONLY", "true").lower() == "true"
ICON_PATH = os.environ.get("OPRYGRAM_ICON", "").strip()
TG_API_ID = os.environ.get("TG_API_ID", "").strip()
TG_API_HASH = os.environ.get("TG_API_HASH", "").strip()
DEFAULT_SERVER_HOST = os.environ.get("DEFAULT_SERVER_HOST", "").strip()
DEFAULT_SERVER_PORT = os.environ.get("DEFAULT_SERVER_PORT", "").strip()

BG_HEX = "#120407"
BG_RGBA = (18, 4, 7, 255)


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

    # Adaptive icon backgrounds -> solid #120407 matching DamonGram icon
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

    print(f"[OK] Applied DamonGram icon across {replaced} resource file(s)")



# ---------------------------------------------------------------------------
# DamonGram "Vampire Blood" dark theme (same palette as the DamonGram app).
# ---------------------------------------------------------------------------
VAMPIRE_OVERRIDES = {
    "windowBackgroundWhite": "#120407",
    "windowBackgroundGray": "#080203",
    "windowBackgroundWhiteBlackText": "#FFF0F2",
    "windowBackgroundWhiteGrayText": "#CFA0AA",
    "windowBackgroundWhiteGrayText2": "#B8848F",
    "windowBackgroundWhiteBlueText": "#FF3B5C",
    "windowBackgroundWhiteBlueText2": "#FF4D6D",
    "windowBackgroundWhiteBlueText3": "#FF4D6D",
    "windowBackgroundWhiteBlueText4": "#FF3B5C",
    "windowBackgroundWhiteBlueText5": "#FF4D6D",
    "windowBackgroundWhiteBlueText6": "#FF4D6D",
    "windowBackgroundWhiteBlueText7": "#FF4D6D",
    "windowBackgroundWhiteBlueButton": "#E5193B",
    "windowBackgroundWhiteBlueIcon": "#FF3B5C",
    "windowBackgroundChecked": "#B8142E",
    "dialogBackground": "#160509",
    "dialogBackgroundGray": "#0B0204",
    "dialogTextBlack": "#FFF0F2",
    "dialogTextBlue": "#FF4D6D",
    "dialogTextBlue2": "#FF4D6D",
    "dialogTextBlue3": "#FF4D6D",
    "dialogTextBlue4": "#FF4D6D",
    "dialogButton": "#FF4D6D",
    "dialogButtonSelector": "#33FF2A4B",
    "actionBarDefault": "#1A050A",
    "actionBarDefaultTitle": "#FFF0F2",
    "actionBarDefaultSubtitle": "#D9A8B2",
    "actionBarDefaultIcon": "#FFF0F2",
    "actionBarDefaultSearch": "#FFF0F2",
    "actionBarDefaultSearchPlaceholder": "#B8848F",
    "actionBarDefaultArchived": "#1A050A",
    "actionBarDefaultSubmenuBackground": "#1F070C",
    "actionBarDefaultSelector": "#33FF2A4B",
    "actionBarActionModeDefault": "#24080F",
    "actionBarActionModeDefaultTop": "#140407",
    "chats_actionBackground": "#D91638",
    "chats_actionPressedBackground": "#FF2A4B",
    "chats_actionIcon": "#FFFFFF",
    "chats_unreadCounter": "#E5193B",
    "chats_unreadCounterMuted": "#59222D",
    "chats_name": "#FFF0F2",
    "chats_nameMessage": "#D9A8B2",
    "chats_message": "#B8848F",
    "chats_date": "#A8747F",
    "chats_menuBackground": "#140407",
    "chats_menuTopBackground": "#24080F",
    "chats_menuItemText": "#FFF0F2",
    "chats_menuItemIcon": "#FF4D6D",
    "chat_inBubble": "#1E070D",
    "chat_inBubbleSelected": "#360D17",
    "chat_outBubble": "#6B0E21",
    "chat_outBubbleSelected": "#8C142D",
    "chat_messagePanelBackground": "#160509",
    "chat_messagePanelText": "#FFF0F2",
    "chat_messagePanelHint": "#A8747F",
    "chat_messagePanelSend": "#FF2A4B",
    "chat_messagePanelIcons": "#D9A8B2",
    "chat_goDownButtonCounterBackground": "#E5193B",
    "chat_inTimeText": "#B8848F",
    "chat_outTimeText": "#F0B6C1",
    "chat_outSentCheck": "#FF6B84",
    "chat_outSentClock": "#F0B6C1",
    "switchTrack": "#4A1822",
    "switchTrackChecked": "#E5193B",
    "checkboxCheck": "#FFFFFF",
    "radioBackgroundChecked": "#FF2A4B",
    "featuredStickers_addButton": "#E5193B",
    "featuredStickers_addButtonPressed": "#FF2A4B",
    "player_progress": "#FF2A4B",
    "progressCircle": "#FF2A4B",
    "listSelectorSDK21": "#26FF2A4B",
    "divider": "#2E0C14",
}


def hex_to_signed_argb(h: str) -> str:
    val = int(h.lstrip("#"), 16)
    if len(h.lstrip("#")) == 6:
        val |= 0xFF000000
    if val >= 0x80000000:
        val -= 0x100000000
    return str(val)


def apply_damongram_theme(root: Path) -> None:
    night = root / "TMessagesProj/src/main/assets/night.attheme"
    if night.is_file():
        lines = night.read_text(encoding="utf-8", errors="replace").splitlines()
        existing, order = {}, []
        for line in lines:
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                k = k.strip()
                if k not in existing:
                    order.append(k)
                existing[k] = v.strip()
        for k, col in VAMPIRE_OVERRIDES.items():
            if k not in existing:
                order.append(k)
            existing[k] = hex_to_signed_argb(col)
        night.write_text("\n".join(f"{k}={existing[k]}" for k in order) + "\n", encoding="utf-8")
        print(f"[OK] DamonGram blood-red night.attheme ({len(VAMPIRE_OVERRIDES)} colors)")

    theme_java = root / "TMessagesProj/src/main/java/org/telegram/ui/ActionBar/Theme.java"
    if theme_java.is_file():
        text = theme_java.read_text(encoding="utf-8")
        text = text.replace("themes.add(currentDayTheme = defaultTheme = themeInfo);", "themes.add(themeInfo);", 1)
        text = text.replace(
            'themesDict.put("Night", themeInfo);',
            'themesDict.put("Night", currentDayTheme = defaultTheme = currentNightTheme = themeInfo);',
            1,
        )
        text = text.replace(
            'themeInfo.previewBackgroundColor = 0xff535659;\n        themeInfo.previewInColor = 0xff747A84;\n        themeInfo.previewOutColor = 0xff75A2E6;',
            'themeInfo.previewBackgroundColor = 0xff160509;\n        themeInfo.previewInColor = 0xff280910;\n        themeInfo.previewOutColor = 0xff8c142d;',
        )
        theme_java.write_text(text, encoding="utf-8")
        print("[OK] Theme.java boots directly into DamonGram Night (Vampire Blood)")

    # DamonGram welcome / call-to-action strings
    res = root / "TMessagesProj/src/main/res"
    for xml in sorted(res.glob("values*/strings.xml")):
        txt = xml.read_text(encoding="utf-8")
        orig = txt
        txt = re.sub(
            r'(<string\s+name="NoChats"(?:\s+[^>]*)?>)(.*?)(</string>)',
            r'\g<1>🩸 DamonGram · The Vampire Diaries\g<3>',
            txt, count=1, flags=re.DOTALL,
        )
        txt = re.sub(
            r'(<string\s+name="StartMessaging"(?:\s+[^>]*)?>)(.*?)(</string>)',
            r'\g<1>ВОЙТИ В НОЧЬ\g<3>',
            txt, count=1, flags=re.DOTALL,
        )
        if txt != orig:
            xml.write_text(txt, encoding="utf-8")


def remove_telegram_and_enforce_damongram(root: Path) -> None:
    servers = root / "TMessagesProj/src/main/java/org/telegram/owpengram/OwpengramServers.java"
    if servers.is_file():
        text = servers.read_text(encoding="utf-8")
        text = text.replace(
            "        result.add(telegramServer());\n",
            "        // No official Telegram cloud in DamonGram.\n",
        )
        text = text.replace(
            's.description        = "This is a test OwpenGram server.";',
            's.description        = "DamonGram \u2014 \u0431\u0435\u0441\u043f\u043b\u0430\u0442\u043d\u044b\u0439 \u043f\u0443\u0431\u043b\u0438\u0447\u043d\u044b\u0439 \u0441\u0435\u0440\u0432\u0435\u0440";',
        )
        text = text.replace(
            '        String supersededLogo = null;\n        boolean changed = false;\n',
            '        String supersededLogo = null;\n        boolean changed = false;\n\n'
            '        // DamonGram branding always wins over the upstream server display name.\n'
            '        if (ID_OWPENGRAM.equals(server.id)) {\n'
            '            name = "DamonGram";\n'
            '            description = "DamonGram \u2014 \u0431\u0435\u0441\u043f\u043b\u0430\u0442\u043d\u044b\u0439 \u043f\u0443\u0431\u043b\u0438\u0447\u043d\u044b\u0439 \u0441\u0435\u0440\u0432\u0435\u0440";\n'
            '        }\n',
        )
        servers.write_text(text, encoding="utf-8")
        print("[OK] Removed Telegram cloud from server list; enforced DamonGram server branding")

    for rel in (
        "TMessagesProj/src/main/java/org/telegram/messenger/FilesMigrationService.java",
        "TMessagesProj/src/main/java/org/telegram/messenger/ImageLoader.java",
        "TMessagesProj/src/main/java/org/telegram/messenger/LocaleController.java",
        "TMessagesProj/src/main/java/org/telegram/messenger/ContactsController.java",
        "TMessagesProj/src/main/java/org/telegram/ui/Components/ChatAttachAlertDocumentLayout.java",
        "TMessagesProj/src/main/java/org/telegram/messenger/MediaController.java",
    ):
        f = root / rel
        if f.is_file():
            t = f.read_text(encoding="utf-8")
            if '"OwpenGram"' in t:
                f.write_text(t.replace('"OwpenGram"', '"DamonGram"'), encoding="utf-8")
                print(f"[OK] DamonGram folder/brand string: {rel}")



def apply_vampire_wallpaper(root: Path) -> None:
    """Replace the built-in chat wallpaper pattern with a gothic Vampire Diaries motif."""
    parts = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<!-- DamonGram "The Vampire Diaries" gothic blood wallpaper pattern -->',
        '<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="2960" viewBox="0 0 1440 2960">',
    ]
    # Gothic pointed arches in three columns
    for cx in (240, 720, 1200):
        for row in range(0, 2960, 420):
            y = row
            parts.append(
                f'<path d="M{cx-180} {y+420} L{cx-180} {y+150} '
                f'Q{cx-180} {y+60} {cx} {y} Q{cx+180} {y+60} {cx+180} {y+150} '
                f'L{cx+180} {y+420}" fill="none" stroke="#000000" stroke-width="3" opacity="0.55"/>'
            )
            parts.append(
                f'<path d="M{cx-150} {y+420} L{cx-150} {y+165} '
                f'Q{cx-150} {y+90} {cx} {y+42} Q{cx+150} {y+90} {cx+150} {y+165} '
                f'L{cx+150} {y+420}" fill="none" stroke="#000000" stroke-width="2" opacity="0.35"/>'
            )
            # Gothic rose window circle at the apex
            parts.append(
                f'<circle cx="{cx}" cy="{y+150}" r="34" fill="none" stroke="#000000" stroke-width="3" opacity="0.7"/>'
            )
            parts.append(
                f'<circle cx="{cx}" cy="{y+150}" r="12" fill="#000000" opacity="0.65"/>'
            )
            # Blood drop hanging from the arch
            parts.append(
                f'<path d="M{cx} {y+208} C{cx-13} {y+230} {cx-16} {y+245} {cx} {y+252} '
                f'C{cx+16} {y+245} {cx+13} {y+230} {cx} {y+208} Z" fill="#000000" opacity="0.75"/>'
            )
            # Small gothic cross below the rose
            parts.append(
                f'<path d="M{cx} {y+290} L{cx} {y+344} M{cx-16} {y+310} L{cx+16} {y+310}" '
                f'fill="none" stroke="#000000" stroke-width="4" opacity="0.5"/>'
            )
    # Bat silhouettes scattered between arches
    bat = "M0 0 C8 -10 18 -12 26 -4 C34 -12 44 -10 52 0 C44 -2 38 2 34 8 C30 2 22 2 18 8 C14 2 8 -2 0 0 Z"
    for bx, by, scale in (
        (120, 210, 1.1), (960, 340, 0.9), (480, 630, 1.2), (1320, 840, 0.8),
        (300, 1050, 1.0), (1140, 1260, 1.1), (600, 1470, 0.85), (60, 1680, 1.0),
        (840, 1890, 1.15), (1260, 2100, 0.9), (420, 2310, 1.0), (1020, 2520, 1.1),
        (180, 2730, 0.85), (720, 2850, 1.0),
    ):
        parts.append(
            f'<g transform="translate({bx},{by}) scale({scale})" opacity="0.6">'
            f'<path d="{bat}" fill="#000000"/></g>'
        )
    # Crimson thorn vines along the edges
    for side, x in (("left", 24), ("right", 1416)):
        for y in range(60, 2960, 240):
            d = -1 if side == "left" else 1
            parts.append(
                f'<path d="M{x} {y} Q{x+40*d} {y+60} {x} {y+120} '
                f'Q{x-25*d} {y+180} {x} {y+240}" fill="none" stroke="#000000" stroke-width="3" opacity="0.45"/>'
            )
            parts.append(
                f'<path d="M{x+20*d} {y+45} L{x+52*d} {y+32} L{x+30*d} {y+68} Z" fill="#000000" opacity="0.55"/>'
            )
    parts.append('</svg>')
    pattern = root / "TMessagesProj/src/main/res/raw/owpg_grid_pattern.svg"
    if pattern.is_file():
        pattern.write_text("\n".join(parts) + "\n", encoding="utf-8")
        print("[OK] Gothic Vampire Diaries chat wallpaper pattern installed")
    else:
        print("[SKIP] Wallpaper pattern SVG not found")

    theme_java = root / "TMessagesProj/src/main/java/org/telegram/ui/ActionBar/Theme.java"
    if theme_java.is_file():
        text = theme_java.read_text(encoding="utf-8")
        text = text.replace(
            "public static final int[] OWPENGRAM_DEFAULT_DAY_COLORS = {0xffa9cdfa, 0xffcfe3ff, 0xffe8f1ff, 0xff8fbaf5};",
            "public static final int[] OWPENGRAM_DEFAULT_DAY_COLORS = {0xff6b0e21, 0xffb8142e, 0xffd91638, 0xff8c142d};",
        )
        text = text.replace(
            "public static final int[] OWPENGRAM_DEFAULT_NIGHT_COLORS = {0xff1e40af, 0xff2563eb, 0xff7db4ff, 0xff5b9dff};",
            "public static final int[] OWPENGRAM_DEFAULT_NIGHT_COLORS = {0xff6b0e21, 0xffd91638, 0xffe5193b, 0xff8c142d};",
        )
        text = text.replace("public static final int OWPENGRAM_DEFAULT_NIGHT_INTENSITY = -55;",
                            "public static final int OWPENGRAM_DEFAULT_NIGHT_INTENSITY = -38;")
        theme_java.write_text(text, encoding="utf-8")
        print("[OK] Wallpaper tint palette switched to DamonGram blood-red")

    # Dark crimson duotone for menu illustration drawables so every screen matches the theme
    try:
        from PIL import Image
        res_dirs = [
            root / "TMessagesProj_AppStandalone/src/main/res",
            root / "TMessagesProj/src/main/res",
        ]
        targets = (
            "menu_feature_gift.png", "menu_feature_sms.png", "menu_premium_main.png",
            "menu_sms_history.png", "permissions_sms.png", "large_sms_code.png",
        )
        tinted = 0
        for rd in res_dirs:
            for png in sorted(rd.glob("drawable*/" + "*")):
                if png.name not in targets or png.suffix.lower() != ".png":
                    continue
                img = Image.open(png).convert("RGBA")
                r, g, b, a = img.split()
                # Map red channel intensity to a burgundy -> scarlet gradient
                red = r.point(lambda v: min(255, int(70 + v * 0.72)))
                green = r.point(lambda v: int(6 + v * 0.20))
                blue = r.point(lambda v: int(14 + v * 0.24))
                out = Image.merge("RGBA", (red, green, blue, a))
                out.save(png)
                tinted += 1
        if tinted:
            print(f"[OK] Blood-red duotone applied to {tinted} menu illustrations")
    except Exception as exc:
        print(f"[WARN] Illustration duotone skipped: {exc}")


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

    # 9. DamonGram vampire blood theme + no-Telegram public server
    apply_damongram_theme(root)
    remove_telegram_and_enforce_damongram(root)
    apply_vampire_wallpaper(root)

    print(f"[DONE] DamonGram rebrand complete: app={APP_NAME}, handle=@{APP_HANDLE}, package={APP_PACKAGE}, arm64_only={ARM64_ONLY}, build={BUILD_NUM}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
