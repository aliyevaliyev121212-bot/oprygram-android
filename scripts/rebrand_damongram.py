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

DAMON_WHITE_OVERRIDES = {
    "windowBackgroundWhite": "#FFFFFF",
    "windowBackgroundGray": "#F4F5F7",
    "windowBackgroundWhiteBlackText": "#180A0D",
    "windowBackgroundWhiteGrayText": "#6E545A",
    "windowBackgroundWhiteGrayText2": "#8A6F75",
    "windowBackgroundWhiteBlueText": "#C91432",
    "windowBackgroundWhiteBlueText2": "#D91638",
    "windowBackgroundWhiteBlueText3": "#D91638",
    "windowBackgroundWhiteBlueText4": "#C91432",
    "windowBackgroundWhiteBlueText5": "#D91638",
    "windowBackgroundWhiteBlueText6": "#D91638",
    "windowBackgroundWhiteBlueText7": "#D91638",
    "windowBackgroundWhiteBlueButton": "#D91638",
    "windowBackgroundWhiteBlueIcon": "#C91432",
    "windowBackgroundChecked": "#B8142E",
    "dialogBackground": "#FFFFFF",
    "dialogBackgroundGray": "#F4F5F7",
    "dialogTextBlack": "#180A0D",
    "dialogTextBlue": "#D91638",
    "dialogTextBlue2": "#D91638",
    "dialogTextBlue3": "#D91638",
    "dialogTextBlue4": "#D91638",
    "dialogButton": "#D91638",
    "dialogButtonSelector": "#22D91638",
    "actionBarDefault": "#B8142E",
    "actionBarDefaultTitle": "#FFFFFF",
    "actionBarDefaultSubtitle": "#FFE2E7",
    "actionBarDefaultIcon": "#FFFFFF",
    "actionBarDefaultSearch": "#FFFFFF",
    "actionBarDefaultSearchPlaceholder": "#FFD0D8",
    "actionBarDefaultArchived": "#9E1027",
    "actionBarDefaultSubmenuBackground": "#FFFFFF",
    "actionBarDefaultSelector": "#33FFFFFF",
    "actionBarActionModeDefault": "#FFFFFF",
    "actionBarActionModeDefaultTop": "#9E1027",
    "chats_actionBackground": "#D91638",
    "chats_actionPressedBackground": "#B8142E",
    "chats_actionIcon": "#FFFFFF",
    "chats_unreadCounter": "#D91638",
    "chats_unreadCounterMuted": "#C9B3B8",
    "chats_name": "#180A0D",
    "chats_nameMessage": "#5E4349",
    "chats_message": "#7A5F65",
    "chats_date": "#8A6F75",
    "chats_menuBackground": "#FFFFFF",
    "chats_menuTopBackground": "#B8142E",
    "chats_menuItemText": "#180A0D",
    "chats_menuItemIcon": "#C91432",
    "chat_inBubble": "#F4F5F7",
    "chat_inBubbleSelected": "#FDE6EA",
    "chat_outBubble": "#FCE0E5",
    "chat_outBubbleSelected": "#F7C5CE",
    "chat_messagePanelBackground": "#FFFFFF",
    "chat_messagePanelText": "#180A0D",
    "chat_messagePanelHint": "#8A6F75",
    "chat_messagePanelSend": "#D91638",
    "chat_messagePanelIcons": "#6E545A",
    "chat_goDownButtonCounterBackground": "#D91638",
    "chat_inTimeText": "#7A5F65",
    "chat_outTimeText": "#9E1027",
    "chat_outSentCheck": "#D91638",
    "chat_outSentClock": "#9E1027",
    "switchTrack": "#D6C5C9",
    "switchTrackChecked": "#D91638",
    "checkboxCheck": "#FFFFFF",
    "radioBackgroundChecked": "#D91638",
    "featuredStickers_addButton": "#D91638",
    "featuredStickers_addButtonPressed": "#B8142E",
    "player_progress": "#D91638",
    "progressCircle": "#D91638",
    "listSelectorSDK21": "#1AD91638",
    "divider": "#EDE4E6",
}

DAMON_BLACK_OVERRIDES = {
    "windowBackgroundWhite": "#000000",
    "windowBackgroundGray": "#000000",
    "windowBackgroundWhiteBlackText": "#F5F5F7",
    "windowBackgroundWhiteGrayText": "#9E9EA6",
    "windowBackgroundWhiteGrayText2": "#787882",
    "windowBackgroundWhiteBlueText": "#FF2A4B",
    "windowBackgroundWhiteBlueText2": "#FF4D6D",
    "windowBackgroundWhiteBlueText3": "#FF4D6D",
    "windowBackgroundWhiteBlueText4": "#FF2A4B",
    "windowBackgroundWhiteBlueText5": "#FF4D6D",
    "windowBackgroundWhiteBlueText6": "#FF4D6D",
    "windowBackgroundWhiteBlueText7": "#FF4D6D",
    "windowBackgroundWhiteBlueButton": "#E5193B",
    "windowBackgroundWhiteBlueIcon": "#FF2A4B",
    "windowBackgroundChecked": "#B8142E",
    "dialogBackground": "#0A0A0C",
    "dialogBackgroundGray": "#000000",
    "dialogTextBlack": "#F5F5F7",
    "dialogTextBlue": "#FF4D6D",
    "dialogTextBlue2": "#FF4D6D",
    "dialogTextBlue3": "#FF4D6D",
    "dialogTextBlue4": "#FF4D6D",
    "dialogButton": "#FF4D6D",
    "dialogButtonSelector": "#33FF2A4B",
    "actionBarDefault": "#000000",
    "actionBarDefaultTitle": "#F5F5F7",
    "actionBarDefaultSubtitle": "#9E9EA6",
    "actionBarDefaultIcon": "#F5F5F7",
    "actionBarDefaultSearch": "#F5F5F7",
    "actionBarDefaultSearchPlaceholder": "#787882",
    "actionBarDefaultArchived": "#000000",
    "actionBarDefaultSubmenuBackground": "#0E0E11",
    "actionBarDefaultSelector": "#33FF2A4B",
    "actionBarActionModeDefault": "#0A0A0C",
    "actionBarActionModeDefaultTop": "#000000",
    "chats_actionBackground": "#E5193B",
    "chats_actionPressedBackground": "#FF2A4B",
    "chats_actionIcon": "#FFFFFF",
    "chats_unreadCounter": "#E5193B",
    "chats_unreadCounterMuted": "#323238",
    "chats_name": "#F5F5F7",
    "chats_nameMessage": "#9E9EA6",
    "chats_message": "#787882",
    "chats_date": "#666670",
    "chats_menuBackground": "#000000",
    "chats_menuTopBackground": "#0A0A0C",
    "chats_menuItemText": "#F5F5F7",
    "chats_menuItemIcon": "#FF2A4B",
    "chat_inBubble": "#101014",
    "chat_inBubbleSelected": "#221218",
    "chat_outBubble": "#520A18",
    "chat_outBubbleSelected": "#700E21",
    "chat_messagePanelBackground": "#000000",
    "chat_messagePanelText": "#F5F5F7",
    "chat_messagePanelHint": "#787882",
    "chat_messagePanelSend": "#FF2A4B",
    "chat_messagePanelIcons": "#9E9EA6",
    "chat_goDownButtonCounterBackground": "#E5193B",
    "chat_inTimeText": "#787882",
    "chat_outTimeText": "#E0A8B2",
    "chat_outSentCheck": "#FF6B84",
    "chat_outSentClock": "#E0A8B2",
    "switchTrack": "#2C2C32",
    "switchTrackChecked": "#E5193B",
    "checkboxCheck": "#FFFFFF",
    "radioBackgroundChecked": "#FF2A4B",
    "featuredStickers_addButton": "#E5193B",
    "featuredStickers_addButtonPressed": "#FF2A4B",
    "player_progress": "#FF2A4B",
    "progressCircle": "#FF2A4B",
    "listSelectorSDK21": "#26FF2A4B",
    "divider": "#141418",
}


def hex_to_signed_argb(h: str) -> str:
    val = int(h.lstrip("#"), 16)
    if len(h.lstrip("#")) == 6:
        val |= 0xFF000000
    if val >= 0x80000000:
        val -= 0x100000000
    return str(val)


def patch_attheme(path: Path, overrides: dict) -> bool:
    if not path.is_file():
        return False
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    existing, order = {}, []
    for line in lines:
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            k = k.strip()
            if k not in existing:
                order.append(k)
            existing[k] = v.strip()
    for k, col in overrides.items():
        if k not in existing:
            order.append(k)
        existing[k] = hex_to_signed_argb(col)
    path.write_text("\n".join(f"{k}={existing[k]}" for k in order) + "\n", encoding="utf-8")
    return True


def apply_damongram_theme(root: Path) -> None:
    if patch_attheme(root / "TMessagesProj/src/main/assets/night.attheme", VAMPIRE_OVERRIDES):
        print(f"[OK] Damon Red (night.attheme, {len(VAMPIRE_OVERRIDES)} colors)")
    if patch_attheme(root / "TMessagesProj/src/main/assets/day.attheme", DAMON_WHITE_OVERRIDES):
        print(f"[OK] Damon White (day.attheme, {len(DAMON_WHITE_OVERRIDES)} colors)")
    if patch_attheme(root / "TMessagesProj/src/main/assets/darkblue.attheme", DAMON_BLACK_OVERRIDES):
        print(f"[OK] Damon Black AMOLED (darkblue.attheme, {len(DAMON_BLACK_OVERRIDES)} colors)")

    theme_java = root / "TMessagesProj/src/main/java/org/telegram/ui/ActionBar/Theme.java"
    if theme_java.is_file():
        text = theme_java.read_text(encoding="utf-8")
        text = text.replace("themes.add(currentDayTheme = defaultTheme = themeInfo);", "themes.add(themeInfo);", 1)
        text = text.replace(
            'themesDict.put("Night", themeInfo);',
            'themesDict.put("Night", currentDayTheme = defaultTheme = currentNightTheme = themeInfo);',
            1,
        )
        # Preview colors for Damon Red (Night), Damon White (Day), Damon Black (Dark Blue)
        text = text.replace(
            'themeInfo.previewBackgroundColor = 0xff535659;\n        themeInfo.previewInColor = 0xff747A84;\n        themeInfo.previewOutColor = 0xff75A2E6;',
            'themeInfo.previewBackgroundColor = 0xff160509;\n        themeInfo.previewInColor = 0xff280910;\n        themeInfo.previewOutColor = 0xff8c142d;',
        )
        text = text.replace(
            'themeInfo.previewBackgroundColor = 0xffffffff;\n        themeInfo.previewInColor = 0xffebeef4;\n        themeInfo.previewOutColor = 0xff7cb2fe;',
            'themeInfo.previewBackgroundColor = 0xffffffff;\n        themeInfo.previewInColor = 0xfff4f5f7;\n        themeInfo.previewOutColor = 0xffd91638;',
        )
        text = text.replace(
            'themeInfo.previewBackgroundColor = 0xff5f6e82;\n        themeInfo.previewInColor = 0xff76869c;\n        themeInfo.previewOutColor = 0xff82a8e3;',
            'themeInfo.previewBackgroundColor = 0xff000000;\n        themeInfo.previewInColor = 0xff101014;\n        themeInfo.previewOutColor = 0xff8c142d;',
        )
        # User-facing names for the 3 DamonGram themes
        text = text.replace(
            '            } else if ("Dark Blue".equals(name)) {\n                return getString(R.string.ThemeDark);\n',
            '            } else if ("Dark Blue".equals(name)) {\n                return "Damon Black";\n',
        )
        text = text.replace(
            '            } else if ("Day".equals(name)) {\n                return getString(R.string.ThemeDay);\n',
            '            } else if ("Day".equals(name)) {\n                return "Damon White";\n',
        )
        text = text.replace(
            '            } else if ("Night".equals(name)) {\n                return getString(R.string.ThemeNight);\n',
            '            } else if ("Night".equals(name)) {\n                return "Damon Red";\n',
        )
        theme_java.write_text(text, encoding="utf-8")
        print("[OK] Theme.java configured with Damon Red, Damon White, and Damon Black")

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
        # 5. Keep existing OwpenGram branding replaced everywhere, including custom/cached servers
        text = text.replace(
            '        OwpengramServer s = getServerForAccount(accountNum);\n        return (s != null) ? s.name : null;',
            '        OwpengramServer s = getServerForAccount(accountNum);\n'
            '        if (s == null || s.name == null) return null;\n'
            '        if ("owpengram".equalsIgnoreCase(s.name.trim())) return "DamonGram";\n'
            '        return s.name;',
        )
        text = text.replace(
            '        if (TextUtils.isEmpty(name)) {\n            // Straight from the resources: this runs inside LocaleController\'s string lookup.\n            name = ApplicationLoader.applicationContext.getString(R.string.AppName);\n        }',
            '        if ("owpengram".equalsIgnoreCase(name)) {\n'
            '            name = "DamonGram";\n'
            '        }\n'
            '        if (TextUtils.isEmpty(name)) {\n'
            '            // Straight from the resources: this runs inside LocaleController\'s string lookup.\n'
            '            name = ApplicationLoader.applicationContext.getString(R.string.AppName);\n'
            '        }',
        )
        servers.write_text(text, encoding="utf-8")
        print("[OK] Removed Telegram cloud from server list; enforced DamonGram server branding")

    for rel in (
        "TMessagesProj/src/main/java/org/telegram/messenger/FilesMigrationService.java",
        "TMessagesProj/src/main/java/org/telegram/messenger/ImageLoader.java",
        "TMessagesProj/src/main/java/org/telegram/messenger/LocaleController.java",
        "TMessagesProj/src/main/java/org/telegram/messenger/ContactsController.java",
        "TMessagesProj/src/main/java/org/telegram/messenger/MessagesController.java",
        "TMessagesProj/src/main/java/org/telegram/messenger/OSMMapsProvider.java",
        "TMessagesProj/src/main/java/org/telegram/ui/Components/ChatAttachAlertDocumentLayout.java",
        "TMessagesProj/src/main/java/org/telegram/messenger/MediaController.java",
        "TMessagesProj/src/main/java/org/telegram/ui/SettingsActivity.java",
        "TMessagesProj/src/main/java/org/telegram/ui/ProfileActivity.java",
    ):
        f = root / rel
        if f.is_file():
            t = f.read_text(encoding="utf-8")
            nt = (
                t.replace('"OwpenGram Images"', '"DamonGram Images"')
                 .replace('"OwpenGram Video"', '"DamonGram Video"')
                 .replace('"OwpenGram Audio"', '"DamonGram Audio"')
                 .replace('"OwpenGram Documents"', '"DamonGram Documents"')
                 .replace('"OwpenGram Files"', '"DamonGram Files"')
                 .replace('"OwpenGram Stories"', '"DamonGram Stories"')
                 .replace('"OwpenGram "', '"DamonGram "')
                 .replace('"OwpenGram/"', '"DamonGram/"')
                 .replace('"OwpenGram"', '"DamonGram"')
            )
            if nt != t:
                f.write_text(nt, encoding="utf-8")
                print(f"[OK] DamonGram folder/brand string: {rel}")



def apply_vampire_wallpaper(root: Path) -> None:
    """Replace the built-in chat wallpaper pattern with an ornate gothic Vampire Diaries motif."""
    parts = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<!-- DamonGram "The Vampire Diaries" ornate gothic blood wallpaper pattern -->',
        '<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="2960" viewBox="0 0 1440 2960">',
    ]
    # Delicate filigree diamond lattice background
    for gx in range(0, 1441, 240):
        for gy in range(0, 2961, 240):
            parts.append(
                f'<path d="M{gx} {gy+120} L{gx+120} {gy} L{gx+240} {gy+120} L{gx+120} {gy+240} Z" '
                f'fill="none" stroke="#000000" stroke-width="1.5" opacity="0.22"/>'
            )
            parts.append(
                f'<circle cx="{gx+120}" cy="{gy+120}" r="18" fill="none" stroke="#000000" stroke-width="1.5" opacity="0.25"/>'
            )
            # 4-point vampire star inside each diamond
            parts.append(
                f'<path d="M{gx+120} {gy+92} L{gx+128} {gy+112} L{gx+148} {gy+120} L{gx+128} {gy+128} '
                f'L{gx+120} {gy+148} L{gx+112} {gy+128} L{gx+92} {gy+120} L{gx+112} {gy+112} Z" '
                f'fill="#000000" opacity="0.32"/>'
            )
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
            # Gothic rose window circle + petals at the apex
            parts.append(
                f'<circle cx="{cx}" cy="{y+150}" r="36" fill="none" stroke="#000000" stroke-width="3" opacity="0.7"/>'
            )
            parts.append(
                f'<circle cx="{cx}" cy="{y+150}" r="22" fill="none" stroke="#000000" stroke-width="2" stroke-dasharray="6 6" opacity="0.55"/>'
            )
            parts.append(
                f'<circle cx="{cx}" cy="{y+150}" r="11" fill="#000000" opacity="0.65"/>'
            )
            # Blood drop hanging from the arch
            parts.append(
                f'<path d="M{cx} {y+208} C{cx-13} {y+230} {cx-16} {y+245} {cx} {y+252} '
                f'C{cx+16} {y+245} {cx+13} {y+230} {cx} {y+208} Z" fill="#000000" opacity="0.75"/>'
            )
            # Ornate gothic cross below the rose
            parts.append(
                f'<path d="M{cx} {y+286} L{cx} {y+352} M{cx-20} {y+312} L{cx+20} {y+312}" '
                f'fill="none" stroke="#000000" stroke-width="4" opacity="0.52"/>'
            )
            parts.append(
                f'<circle cx="{cx}" cy="{y+312}" r="6" fill="#000000" opacity="0.6"/>'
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
            f'<g transform="translate({bx},{by}) scale({scale})" opacity="0.62">'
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


def apply_russian_default(root: Path) -> None:
    """Default DamonGram UI language to Russian ('ru') when no explicit language preference is saved."""
    lc = root / "TMessagesProj/src/main/java/org/telegram/messenger/LocaleController.java"
    if not lc.is_file():
        return
    text = lc.read_text(encoding="utf-8")
    old_block = (
        '            if (currentInfo == null && systemDefaultLocale.getLanguage() != null) {\n'
        '                currentInfo = getLanguageFromDict(systemDefaultLocale.getLanguage());\n'
        '            }\n'
        '            if (currentInfo == null) {\n'
        '                currentInfo = getLanguageFromDict(getLocaleString(systemDefaultLocale));\n'
        '                if (currentInfo == null) {\n'
        '                    currentInfo = getLanguageFromDict("en");\n'
        '                }\n'
        '            }'
    )
    new_block = (
        '            if (currentInfo == null) {\n'
        '                currentInfo = getLanguageFromDict("ru");\n'
        '            }\n'
        '            if (currentInfo == null && systemDefaultLocale.getLanguage() != null) {\n'
        '                currentInfo = getLanguageFromDict(systemDefaultLocale.getLanguage());\n'
        '            }\n'
        '            if (currentInfo == null) {\n'
        '                currentInfo = getLanguageFromDict(getLocaleString(systemDefaultLocale));\n'
        '                if (currentInfo == null) {\n'
        '                    currentInfo = getLanguageFromDict("en");\n'
        '                }\n'
        '            }'
    )
    if old_block in text:
        lc.write_text(text.replace(old_block, new_block, 1), encoding="utf-8")
        print("[OK] Default language set to Russian (ru) in LocaleController.java")


DAMON_PROFILE_CONFIG_JAVA = """package org.telegram.owpengram;

import android.content.Context;
import android.content.SharedPreferences;
import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.ApplicationLoader;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.NotificationCenter;
import org.telegram.ui.ActionBar.AlertDialog;
import org.telegram.ui.ActionBar.Theme;
import java.util.Locale;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Настройки профиля DamonGram, адаптированные из exteraGram (https://github.com/exteraSquad/exteraGram, GPL-3.0).
 */
public final class DamonProfileConfig {
    private static final String KEY_HIDE_PHONE = "damon_hide_phone";
    private static final String KEY_SHOW_ID_DC = "damon_show_id_dc";
    private static final String KEY_AVATAR_CORNERS = "damon_avatar_corners";
    private static final String KEY_DEFAULT_PROFILE_TAB = "damon_default_profile_tab";
    private static final String KEY_AVATAR_ORBIT = "damon_avatar_orbit";
    private static final String KEY_TVD_CHAR = "damon_tvd_char";
    private static final String KEY_TVD_FONT = "damon_tvd_font";
    private static final String KEY_VAMPIRE_LANG = "damon_vampire_lang";

    private static final String[][] TVD_CHARACTERS = new String[][] {
        { "🩸", "Damon", "Дэймон Сальваторе" },
        { "📓", "Stefan", "Стефан Сальваторе" },
        { "🌹", "Elena", "Елена Гилберт" },
        { "👑", "Klaus", "Клаус Майклсон" },
        { "🎩", "Elijah", "Элайджа Майклсон" },
        { "💎", "Rebekah", "Ребекка Майклсон" },
        { "🔥", "Kol", "Кол Майклсон" },
        { "🖤", "Katherine", "Кэтрин Пирс" },
        { "✨", "Caroline", "Кэролайн Форбс" },
        { "🕯", "Bonnie", "Бонни Беннет" },
        { "🎸", "Enzo", "Энзо Сент-Джон" },
        { "⚡", "Kai", "Кай Паркер" },
        { "🗡", "Alaric", "Аларик Зальцман" },
        { "🐺", "Hayley", "Хейли Маршалл" },
        { "🔮", "Hope", "Хоуп Майклсон" },
        { "⚜️", "Marcel", "Марсель Жерар" },
        { "🌙", "Freya", "Фрея Майклсон" },
        { "🌸", "Davina", "Давина Клэр" },
        { "⛓", "Tyler", "Тайлер Локвуд" },
        { "🏹", "Jeremy", "Джереми Гилберт" },
        { "🛡", "Matt", "Мэтт Донован" },
        { "💀", "Silas", "Сайлас" },
        { "🧪", "Qetsiyah", "Кетсия" },
        { "⚔️", "Mikael", "Майкл" },
        { "📜", "Finn", "Финн Майклсон" },
        { "🍸", "Camille", "Камилла О’Коннелл" },
        { "🦋", "Aurora", "Аврора де Мартель" },
        { "🐍", "Lucien", "Люсьен Касл" }
    };

    private static final String[] TVD_FONT_NAMES = new String[] {
        "Gothic (𝔇𝔞𝔪𝔬𝔫)",
        "Bold Gothic (𝕯𝖆𝖒𝖔𝖓)",
        "Bold Script (𝓓𝓪𝓶𝓸𝓷)",
        "Double-Struck (𝔻𝕒𝕞𝕠𝕟)",
        "Serif Bold (𝐃𝐚𝐦𝐨𝐧)",
        "Small Caps (ᴅᴀᴍᴏɴ)"
    };

    private static final String ASCII_ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz";
    private static final String[] TVD_FONT_ALPHABETS = new String[] {
        "𝔄𝔅ℭ𝔇𝔈𝔉𝔊ℌℑ𝔍𝔎𝔏𝔐𝔑𝔒𝔓𝔔ℜ𝔖𝔗𝔘𝔙𝔚𝔛𝔜ℨ𝔞𝔟𝔠𝔡𝔢𝔣𝔤𝔥𝔦𝔧𝔨𝔩𝔪𝔫𝔬𝔭𝔮𝔯𝔰𝔱𝔲𝔳𝔴𝔵𝔶𝔷",
        "𝕬𝕭𝕮𝕯𝕰𝕱𝕲𝕳𝕴𝕵𝕶𝕷𝕸𝕹𝕺𝕻𝕼𝕽𝕾𝕿𝖀𝖁𝖂𝖃𝖄𝖅𝖆𝖇𝖈𝖉𝖊𝖋𝖌𝖍𝖎𝖏𝖐𝖑𝖒𝖓𝖔𝖕𝖖𝖗𝖘𝖙𝖚𝖛𝖜𝖝𝖞𝖟",
        "𝓐𝓑𝓒𝓓𝓔𝓕𝓖𝓗𝓘𝓙𝓚𝓛𝓜𝓝𝓞𝓟𝓠𝓡𝓢𝓣𝓤𝓥𝓦𝓧𝓨𝓩𝓪𝓫𝓬𝓭𝓮𝓯𝓰𝓱𝓲𝓳𝓴𝓵𝓶𝓷𝓸𝓹𝓺𝓻𝓼𝓽𝓾𝓿𝔀𝔁𝔂𝔃",
        "𝔸𝔹ℂ𝔻𝔼𝔽𝔾ℍ𝕀𝕁𝕂𝕃𝕄ℕ𝕆ℙℚℝ𝕊𝕋𝕌𝕍𝕎𝕏𝕐ℤ𝕒𝕓𝕔𝕕𝕖𝕗𝕘𝕙𝕚𝕛𝕜𝕝𝕞𝕟𝕠𝕡𝕢𝕣𝕤𝕥𝕦𝕧𝕨𝕩𝕪𝕫",
        "𝐀𝐁𝐂𝐃𝐄𝐅𝐆𝐇𝐈𝐉𝐊𝐋𝐌𝐍𝐎𝐏𝐐𝐑𝐒𝐓𝐔𝐕𝐖𝐗𝐘𝐙𝐚𝐛𝐜𝐝𝐞𝐟𝐠𝐡𝐢𝐣𝐤𝐥𝐦𝐧𝐨𝐩𝐪𝐫𝐬𝐭𝐮𝐯𝐰𝐱𝐲𝐳",
        "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀꜱᴛᴜᴠᴡxʏᴢ"
    };

    private static final ConcurrentHashMap<Integer, String> RES_KEY_CACHE = new ConcurrentHashMap<>();
    private static final java.util.Map<String, String> VAMPIRE_STRINGS = new java.util.HashMap<>();
    private static final java.util.Map<String, String> VAMPIRE_TEXT_FALLBACKS = new java.util.HashMap<>();
    static {
        VAMPIRE_STRINGS.put("SavedMessages", "Дневник Стефана");
        VAMPIRE_STRINGS.put("Contacts", "Клан");
        VAMPIRE_STRINGS.put("Calls", "Зов крови");
        VAMPIRE_STRINGS.put("Settings", "Гримуар");
        VAMPIRE_STRINGS.put("AllChats", "Весь ковен");
        VAMPIRE_STRINGS.put("Chats", "Ковен");
        VAMPIRE_STRINGS.put("Folders", "Круги крови");
        VAMPIRE_STRINGS.put("ChatFolders", "Круги крови");
        VAMPIRE_STRINGS.put("Online", "на охоте");
        VAMPIRE_STRINGS.put("Offline", "в склепе");
        VAMPIRE_STRINGS.put("LastSeenRecently", "был(а) в сумерках");
        VAMPIRE_STRINGS.put("LastSeenJustNow", "только что из тени");
        VAMPIRE_STRINGS.put("LastSeenNow", "только что из тени");
        VAMPIRE_STRINGS.put("Typing", "пишет кровью...");
        VAMPIRE_STRINGS.put("TypeMessage", "Шепнуть в тень...");
        VAMPIRE_STRINGS.put("Message", "Шёпот");
        VAMPIRE_STRINGS.put("Search", "Поиск по Мистик-Фоллс");
        VAMPIRE_STRINGS.put("SearchChats", "Искать в тенях...");
        VAMPIRE_STRINGS.put("SearchGlobal", "Хроники ночи");
        VAMPIRE_STRINGS.put("NewMessageTitle", "Новый шёпот");
        VAMPIRE_STRINGS.put("NewGroup", "Собрать ковен");
        VAMPIRE_STRINGS.put("NewChannel", "Летопись клана");
        VAMPIRE_STRINGS.put("NewSecretChat", "Клятва на крови");
        VAMPIRE_STRINGS.put("ArchivedChats", "Старый склеп");
        VAMPIRE_STRINGS.put("NotificationsAndSounds", "Зов и знаки");
        VAMPIRE_STRINGS.put("PrivacySettings", "Тайны ковена");
        VAMPIRE_STRINGS.put("DataSettings", "Архив гримуара");
        VAMPIRE_STRINGS.put("ChatSettings", "Облик свитков");
        VAMPIRE_STRINGS.put("Appearance", "Облик Мистик-Фоллс");
        VAMPIRE_STRINGS.put("Theme", "Покров ночи");
        VAMPIRE_STRINGS.put("PowerUsage", "Запас вербены");
        VAMPIRE_STRINGS.put("Devices", "Сосуды");
        VAMPIRE_STRINGS.put("SettingsLanguage", "Наречие");
        VAMPIRE_STRINGS.put("Language", "Наречие");
        VAMPIRE_STRINGS.put("Send", "Отправить в ночь");
        VAMPIRE_STRINGS.put("SendMessage", "Прошептать");
        VAMPIRE_STRINGS.put("Reply", "Откликнуться");
        VAMPIRE_STRINGS.put("Forward", "Передать по крови");
        VAMPIRE_STRINGS.put("Copy", "Переписать");
        VAMPIRE_STRINGS.put("Delete", "Сжечь");
        VAMPIRE_STRINGS.put("Edit", "Переписать");
        VAMPIRE_STRINGS.put("Save", "Запечатать");
        VAMPIRE_STRINGS.put("Done", "Свершилось");
        VAMPIRE_STRINGS.put("Cancel", "Отречься");
        VAMPIRE_STRINGS.put("OK", "Клянусь");
        VAMPIRE_STRINGS.put("Pin", "Приковать");
        VAMPIRE_STRINGS.put("Unpin", "Освободить");
        VAMPIRE_STRINGS.put("PinToTop", "Закрепить ритуалом");
        VAMPIRE_STRINGS.put("UnpinFromTop", "Снять ритуал");
        VAMPIRE_STRINGS.put("InviteFriends", "Обратить в клан");
        VAMPIRE_STRINGS.put("MyProfile", "Мой облик");
        VAMPIRE_STRINGS.put("Profile", "Облик");
        VAMPIRE_STRINGS.put("Account", "Душа бессмертного");
        VAMPIRE_STRINGS.put("EditName", "Имя бессмертного");
        VAMPIRE_STRINGS.put("EditProfile", "Изменить облик");
        VAMPIRE_STRINGS.put("Bio", "Клятва / Био");
        VAMPIRE_STRINGS.put("UserBio", "Клятва / Био");
        VAMPIRE_STRINGS.put("Username", "Метка клана");
        VAMPIRE_STRINGS.put("Phone", "Связь смертных");
        VAMPIRE_STRINGS.put("PhoneMobile", "Связь смертных");
        VAMPIRE_STRINGS.put("AnonymousNumber", "Теневой номер +888");
        VAMPIRE_STRINGS.put("SendGift", "Даровать артефакт");
        VAMPIRE_STRINGS.put("Gifts", "Артефакты");
        VAMPIRE_STRINGS.put("Gift", "Артефакт");
        VAMPIRE_STRINGS.put("StarGifts", "Тёмные артефакты");
        VAMPIRE_STRINGS.put("Stars", "Капли крови");
        VAMPIRE_STRINGS.put("TelegramStars", "Кровь DamonGram");
        VAMPIRE_STRINGS.put("ChannelSubscribers", "обращённых");
        VAMPIRE_STRINGS.put("Members", "бессмертных");
        VAMPIRE_STRINGS.put("LogOut", "Уйти в рассвет");
        VAMPIRE_STRINGS.put("AddAccount", "Новый сосуд");
        VAMPIRE_STRINGS.put("MuteNotifications", "Усыпить зов");
        VAMPIRE_STRINGS.put("UnmuteNotifications", "Пробудить зов");
        VAMPIRE_STRINGS.put("ChatsMute", "Усыпить зов");
        VAMPIRE_STRINGS.put("ChatsUnmute", "Пробудить зов");
        VAMPIRE_STRINGS.put("DeleteChat", "Сжечь на рассвете");
        VAMPIRE_STRINGS.put("ClearHistory", "Стереть внушением");
        VAMPIRE_STRINGS.put("BoostChannel", "Питание клана");
        VAMPIRE_STRINGS.put("Stories", "Видения");
        VAMPIRE_STRINGS.put("MyStories", "Мои видения");
        VAMPIRE_STRINGS.put("StickersAndEmoji", "Печати и руны");
        VAMPIRE_STRINGS.put("Reactions", "Отклики крови");
        VAMPIRE_STRINGS.put("AskAQuestion", "Спросить ведьму");
        VAMPIRE_STRINGS.put("TelegramFAQ", "Кодекс Древних");
        VAMPIRE_STRINGS.put("TelegramFeatures", "Силы DamonGram");
        VAMPIRE_STRINGS.put("ShortToday", "этой ночью");
        VAMPIRE_STRINGS.put("Yesterday", "прошлым закатом");
        VAMPIRE_STRINGS.put("ShortNow", "мгновение назад");
        VAMPIRE_STRINGS.put("OpenProfile", "Увидеть облик");
        VAMPIRE_STRINGS.put("Connecting", "Пробуждение...");
        VAMPIRE_STRINGS.put("Updating", "Заклинание связи...");
        VAMPIRE_STRINGS.put("WaitingForNetwork", "Поиск лунного сигнала...");
        VAMPIRE_STRINGS.put("NoMessages", "В этом склепе ещё тихо...");

        VAMPIRE_TEXT_FALLBACKS.put("settings", "Гримуар");
        VAMPIRE_TEXT_FALLBACKS.put("настройки", "Гримуар");
        VAMPIRE_TEXT_FALLBACKS.put("saved messages", "Дневник Стефана");
        VAMPIRE_TEXT_FALLBACKS.put("избранное", "Дневник Стефана");
        VAMPIRE_TEXT_FALLBACKS.put("contacts", "Клан");
        VAMPIRE_TEXT_FALLBACKS.put("контакты", "Клан");
        VAMPIRE_TEXT_FALLBACKS.put("calls", "Зов крови");
        VAMPIRE_TEXT_FALLBACKS.put("звонки", "Зов крови");
        VAMPIRE_TEXT_FALLBACKS.put("online", "на охоте");
        VAMPIRE_TEXT_FALLBACKS.put("в сети", "на охоте");
        VAMPIRE_TEXT_FALLBACKS.put("offline", "в склепе");
        VAMPIRE_TEXT_FALLBACKS.put("не в сети", "в склепе");
        VAMPIRE_TEXT_FALLBACKS.put("typing...", "пишет кровью...");
        VAMPIRE_TEXT_FALLBACKS.put("печатает...", "пишет кровью...");
        VAMPIRE_TEXT_FALLBACKS.put("message", "Шёпот");
        VAMPIRE_TEXT_FALLBACKS.put("сообщение", "Шёпот");
        VAMPIRE_TEXT_FALLBACKS.put("search", "Поиск по Мистик-Фоллс");
        VAMPIRE_TEXT_FALLBACKS.put("поиск", "Поиск по Мистик-Фоллс");
        VAMPIRE_TEXT_FALLBACKS.put("all chats", "Весь ковен");
        VAMPIRE_TEXT_FALLBACKS.put("все чаты", "Весь ковен");
        VAMPIRE_TEXT_FALLBACKS.put("chats", "Ковен");
        VAMPIRE_TEXT_FALLBACKS.put("чаты", "Ковен");
        VAMPIRE_TEXT_FALLBACKS.put("my profile", "Мой облик");
        VAMPIRE_TEXT_FALLBACKS.put("мой профиль", "Мой облик");
        VAMPIRE_TEXT_FALLBACKS.put("notifications and sounds", "Зов и знаки");
        VAMPIRE_TEXT_FALLBACKS.put("уведомления и звуки", "Зов и знаки");
        VAMPIRE_TEXT_FALLBACKS.put("privacy and security", "Тайны ковена");
        VAMPIRE_TEXT_FALLBACKS.put("конфиденциальность", "Тайны ковена");
        VAMPIRE_TEXT_FALLBACKS.put("data and storage", "Архив гримуара");
        VAMPIRE_TEXT_FALLBACKS.put("данные и память", "Архив гримуара");
        VAMPIRE_TEXT_FALLBACKS.put("chat settings", "Облик свитков");
        VAMPIRE_TEXT_FALLBACKS.put("настройки чатов", "Облик свитков");
        VAMPIRE_TEXT_FALLBACKS.put("language", "Наречие");
        VAMPIRE_TEXT_FALLBACKS.put("язык", "Наречие");
        VAMPIRE_TEXT_FALLBACKS.put("devices", "Сосуды");
        VAMPIRE_TEXT_FALLBACKS.put("устройства", "Сосуды");
        VAMPIRE_TEXT_FALLBACKS.put("gifts", "Артефакты");
        VAMPIRE_TEXT_FALLBACKS.put("подарки", "Артефакты");
        VAMPIRE_TEXT_FALLBACKS.put("last seen recently", "был(а) в сумерках");
        VAMPIRE_TEXT_FALLBACKS.put("был(а) недавно", "был(а) в сумерках");
        VAMPIRE_TEXT_FALLBACKS.put("last seen just now", "только что из тени");
        VAMPIRE_TEXT_FALLBACKS.put("был(а) только что", "только что из тени");
    }

    private DamonProfileConfig() {}

    private static SharedPreferences prefs() {
        return MessagesController.getGlobalMainSettings();
    }

    public static boolean isAvatarOrbitEnabled() {
        return prefs().getBoolean(KEY_AVATAR_ORBIT, true);
    }

    public static void setAvatarOrbitEnabled(boolean value) {
        prefs().edit().putBoolean(KEY_AVATAR_ORBIT, value).apply();
    }

    public static boolean isHidePhoneNumber() {
        return prefs().getBoolean(KEY_HIDE_PHONE, false);
    }

    public static void setHidePhoneNumber(boolean value) {
        prefs().edit().putBoolean(KEY_HIDE_PHONE, value).apply();
    }

    /** 0 = Выкл, 1 = Telegram API, 2 = Bot API */
    public static int getShowIdAndDc() {
        return prefs().getInt(KEY_SHOW_ID_DC, 1);
    }

    public static void setShowIdAndDc(int mode) {
        prefs().edit().putInt(KEY_SHOW_ID_DC, Math.max(0, Math.min(2, mode))).apply();
    }

    /** 0 = Круг, 1 = Мягкое скругление, 2 = Скруглённый квадрат */
    public static int getAvatarCornersMode() {
        return prefs().getInt(KEY_AVATAR_CORNERS, 0);
    }

    public static void setAvatarCornersMode(int mode) {
        prefs().edit().putInt(KEY_AVATAR_CORNERS, Math.max(0, Math.min(2, mode))).apply();
    }

    public static int getAvatarRadiusDp(int defaultDp) {
        int mode = getAvatarCornersMode();
        if (mode == 1) return 22;
        if (mode == 2) return 10;
        return defaultDp;
    }

    public static void ensureProfileDefaults() {
        SharedPreferences p = prefs();
        if (!p.getBoolean("damon_v3_profile_defaults", false)) {
            org.telegram.messenger.SharedConfig.profileNewDesign = true;
            p.edit()
                .putBoolean("profileNewDesign", true)
                .putBoolean("damon_v3_profile_defaults", true)
                .apply();
        }
    }

    /** 0 = По умолчанию, 1 = Медиа, 2 = Файлы, 3 = Ссылки */
    public static int getDefaultProfileTab() {
        return prefs().getInt(KEY_DEFAULT_PROFILE_TAB, 0);
    }

    public static void setDefaultProfileTab(int tab) {
        prefs().edit().putInt(KEY_DEFAULT_PROFILE_TAB, Math.max(0, Math.min(3, tab))).apply();
    }

    public static String formatIdAndDc(long peerId, int dcId, boolean isChannelOrSupergroup) {
        int mode = getShowIdAndDc();
        if (mode == 0 || peerId == 0) return null;
        long displayId = peerId;
        if (mode == 2 && isChannelOrSupergroup && peerId > 0) {
            displayId = -1000000000000L - peerId;
        }
        if (dcId > 0) {
            return "ID: " + displayId + " · DC " + dcId;
        }
        return "ID: " + displayId;
    }

    public static String currentThemeDisplayName() {
        Theme.ThemeInfo current = Theme.getCurrentTheme();
        if (current == null) return "Damon Red";
        return current.getName();
    }

    public static void applyDamonTheme(String internalKey) {
        Theme.ThemeInfo info = Theme.getTheme(internalKey);
        if (info == null) return;
        Theme.applyTheme(info);
        Theme.saveCurrentTheme(info, true, false, false);
        NotificationCenter.getGlobalInstance().postNotificationName(NotificationCenter.didSetNewTheme);
    }

    public static void showThemePickerDialog(Context context, Theme.ResourcesProvider resourcesProvider, Runnable onChanged) {
        final String[] labels = new String[] {
            "Damon Red (Тёмно-красная)",
            "Damon White (Светлая)",
            "Damon Black (AMOLED)"
        };
        final String[] keys = new String[] { "Night", "Day", "Dark Blue" };
        AlertDialog.Builder b = new AlertDialog.Builder(context, resourcesProvider);
        b.setTitle("Тема DamonGram");
        b.setItems(labels, (d, which) -> {
            applyDamonTheme(keys[which]);
            if (onChanged != null) onChanged.run();
        });
        b.setNegativeButton("Закрыть", null);
        b.show();
    }

    public static void showProfileSettingsDialog(Context context, Theme.ResourcesProvider resourcesProvider, Runnable onChanged) {
        final String[] idModes = new String[] { "Выкл", "Telegram API", "Bot API" };
        final String[] cornerModes = new String[] { "Круг", "Мягкое скругление", "Скруглённый квадрат" };
        final String[] tabModes = new String[] { "По умолчанию", "Медиа", "Файлы", "Ссылки" };
        final String[] items = new String[] {
            "Стиль профиля (круглый): " + (org.telegram.messenger.SharedConfig.profileNewDesign ? "Вкл" : "Выкл"),
            "Орбита вокруг аватара: " + (isAvatarOrbitEnabled() ? "Вкл" : "Выкл"),
            "Скрывать номер телефона: " + (isHidePhoneNumber() ? "Вкл" : "Выкл"),
            "Показывать ID и DC: " + idModes[getShowIdAndDc()],
            "Скругление аватаров: " + cornerModes[getAvatarCornersMode()],
            "Вкладка профиля: " + tabModes[getDefaultProfileTab()],
            "Тема оформления: " + currentThemeDisplayName(),
            "Вампирский язык: " + (isVampireLanguageEnabled() ? "Вкл (Мистик-Фоллс)" : "Выкл"),
            "Тег Дневники Вампира: " + getTvdTagSummary()
        };
        AlertDialog.Builder b = new AlertDialog.Builder(context, resourcesProvider);
        b.setTitle("Настройки профиля DamonGram");
        b.setItems(items, (d, which) -> {
            if (which == 0) {
                org.telegram.messenger.SharedConfig.toggleProfileNewDesign();
            } else if (which == 1) {
                setAvatarOrbitEnabled(!isAvatarOrbitEnabled());
            } else if (which == 2) {
                setHidePhoneNumber(!isHidePhoneNumber());
            } else if (which == 3) {
                setShowIdAndDc((getShowIdAndDc() + 1) % 3);
            } else if (which == 4) {
                setAvatarCornersMode((getAvatarCornersMode() + 1) % 3);
            } else if (which == 5) {
                setDefaultProfileTab((getDefaultProfileTab() + 1) % 4);
            } else if (which == 6) {
                showThemePickerDialog(context, resourcesProvider, onChanged);
                return;
            } else if (which == 7) {
                setVampireLanguageEnabled(!isVampireLanguageEnabled());
            } else if (which == 8) {
                showTvdTagPickerDialog(context, resourcesProvider, onChanged);
                return;
            }
            if (onChanged != null) onChanged.run();
            AndroidUtilities.runOnUIThread(() -> showProfileSettingsDialog(context, resourcesProvider, onChanged), 60);
        });
        b.setPositiveButton("Готово", null);
        b.show();
    }

    public static boolean isVampireLanguageEnabled() {
        return prefs().getBoolean(KEY_VAMPIRE_LANG, false);
    }

    public static void setVampireLanguageEnabled(boolean value) {
        prefs().edit().putBoolean(KEY_VAMPIRE_LANG, value).apply();
        AndroidUtilities.runOnUIThread(() -> {
            try {
                NotificationCenter.getGlobalInstance().postNotificationName(NotificationCenter.reloadInterface);
                NotificationCenter.getInstance(org.telegram.messenger.UserConfig.selectedAccount)
                    .postNotificationName(NotificationCenter.reloadInterface);
            } catch (Throwable ignore) {}
        });
    }

    public static String applyVampireLanguage(String key, int res, String value) {
        if (value == null || !isVampireLanguageEnabled()) {
            return value;
        }
        String effectiveKey = key;
        if ((effectiveKey == null || effectiveKey.isEmpty()) && res != 0) {
            effectiveKey = RES_KEY_CACHE.get(res);
            if (effectiveKey == null && ApplicationLoader.applicationContext != null) {
                try {
                    effectiveKey = ApplicationLoader.applicationContext.getResources().getResourceEntryName(res);
                } catch (Throwable ignore) {
                    effectiveKey = "";
                }
                RES_KEY_CACHE.putIfAbsent(res, effectiveKey);
            }
        }
        if (effectiveKey != null && !effectiveKey.isEmpty()) {
            String mapped = VAMPIRE_STRINGS.get(effectiveKey);
            if (mapped != null) return mapped;
        }
        String fb = VAMPIRE_TEXT_FALLBACKS.get(value.trim().toLowerCase(Locale.ROOT));
        return fb != null ? fb : value;
    }

    public static String applyVampireLanguage(String key, String value) {
        return applyVampireLanguage(key, 0, value);
    }

    public static int getTvdCharIndex() {
        return prefs().getInt(KEY_TVD_CHAR, -1);
    }

    public static void setTvdCharIndex(int idx) {
        prefs().edit().putInt(KEY_TVD_CHAR, idx).apply();
    }

    public static int getTvdFont() {
        int idx = prefs().getInt(KEY_TVD_FONT, 0);
        if (idx < 0 || idx >= TVD_FONT_ALPHABETS.length) return 0;
        return idx;
    }

    public static void setTvdFont(int idx) {
        prefs().edit().putInt(KEY_TVD_FONT, Math.max(0, Math.min(idx, TVD_FONT_ALPHABETS.length - 1))).apply();
    }

    public static String stylizeAscii(String input, int fontIdx) {
        if (input == null || input.isEmpty()) return "";
        String palette = TVD_FONT_ALPHABETS[Math.max(0, Math.min(fontIdx, TVD_FONT_ALPHABETS.length - 1))];
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < input.length(); i++) {
            char c = input.charAt(i);
            int idx = ASCII_ALPHA.indexOf(c);
            if (idx >= 0) {
                int cp = palette.codePointAt(palette.offsetByCodePoints(0, idx));
                sb.appendCodePoint(cp);
            } else {
                sb.append(c);
            }
        }
        return sb.toString();
    }

    public static String getFormattedTvdTag() {
        int charIdx = getTvdCharIndex();
        if (charIdx < 0 || charIdx >= TVD_CHARACTERS.length) return "";
        int fontIdx = getTvdFont();
        return TVD_CHARACTERS[charIdx][0] + " " + stylizeAscii(TVD_CHARACTERS[charIdx][1], fontIdx);
    }

    public static String getTvdTagSummary() {
        String tag = getFormattedTvdTag();
        return tag.isEmpty() ? "Выкл (выбрать персонажа TVD / Originals)" : tag + " · " + TVD_FONT_NAMES[getTvdFont()];
    }

    public static void showTvdTagPickerDialog(Context context, Theme.ResourcesProvider resourcesProvider, Runnable onChanged) {
        int fontIdx = getTvdFont();
        String currentTag = getFormattedTvdTag();
        final int headerCount = 3;
        final String[] items = new String[headerCount + TVD_CHARACTERS.length];
        items[0] = "🎨 Шрифт: " + TVD_FONT_NAMES[fontIdx] + " (нажми сменить)";
        items[1] = currentTag.isEmpty() ? "📋 Скопировать тег (сначала выбери персонажа)" : "📋 Скопировать: " + currentTag;
        items[2] = "🚫 Убрать тег (Выкл)";
        for (int i = 0; i < TVD_CHARACTERS.length; i++) {
            String styled = TVD_CHARACTERS[i][0] + " " + stylizeAscii(TVD_CHARACTERS[i][1], fontIdx);
            String mark = (i == getTvdCharIndex()) ? " ✓" : "";
            items[headerCount + i] = styled + " — " + TVD_CHARACTERS[i][2] + mark;
        }
        AlertDialog.Builder b = new AlertDialog.Builder(context, resourcesProvider);
        b.setTitle("Теги Дневники Вампира & Originals");
        b.setItems(items, (d, which) -> {
            if (which == 0) {
                setTvdFont((fontIdx + 1) % TVD_FONT_NAMES.length);
                if (onChanged != null) onChanged.run();
                AndroidUtilities.runOnUIThread(() -> showTvdTagPickerDialog(context, resourcesProvider, onChanged), 60);
                return;
            } else if (which == 1) {
                if (!currentTag.isEmpty()) {
                    AndroidUtilities.addToClipboard(currentTag);
                    android.widget.Toast.makeText(context, "Тег скопирован: " + currentTag, android.widget.Toast.LENGTH_SHORT).show();
                }
                return;
            } else if (which == 2) {
                setTvdCharIndex(-1);
                if (onChanged != null) onChanged.run();
                return;
            }
            int charIdx = which - headerCount;
            setTvdCharIndex(charIdx);
            String chosen = getFormattedTvdTag();
            AndroidUtilities.addToClipboard(chosen);
            android.widget.Toast.makeText(context, "Выбран и скопирован: " + chosen, android.widget.Toast.LENGTH_SHORT).show();
            try {
                org.telegram.messenger.NotificationCenter.getInstance(org.telegram.messenger.UserConfig.selectedAccount)
                    .postNotificationName(org.telegram.messenger.NotificationCenter.reloadInterface);
            } catch (Throwable ignore) {}
            if (onChanged != null) onChanged.run();
        });
        b.setPositiveButton("Закрыть", null);
        b.show();
    }
}
"""


def install_damon_profile_settings(root: Path) -> None:
    cfg_path = root / "TMessagesProj/src/main/java/org/telegram/owpengram/DamonProfileConfig.java"
    cfg_path.write_text(DAMON_PROFILE_CONFIG_JAVA, encoding="utf-8")
    print("[OK] Installed DamonProfileConfig.java (exteraGram profile settings, GPL-3.0)")

    # Hook into ProfileActivity.java
    pa = root / "TMessagesProj/src/main/java/org/telegram/ui/ProfileActivity.java"
    if pa.is_file():
        text = pa.read_text(encoding="utf-8")
        # 1. Hide own phone number in phoneRow when enabled
        old_phone = (
            '                        if (user != null && !TextUtils.isEmpty(vcardPhone)) {\n'
            '                            text = PhoneFormat.getInstance().format("+" + vcardPhone);\n'
            '                            phoneNumber = vcardPhone;\n'
            '                        } else if (user != null && !TextUtils.isEmpty(user.phone)) {\n'
            '                            text = PhoneFormat.getInstance().format("+" + user.phone);\n'
            '                            phoneNumber = user.phone;\n'
            '                        } else {'
        )
        new_phone = (
            '                        if (myProfile && org.telegram.owpengram.DamonProfileConfig.isHidePhoneNumber()) {\n'
            '                            text = "Скрыто (DamonGram)";\n'
            '                            phoneNumber = null;\n'
            '                        } else if (user != null && !TextUtils.isEmpty(vcardPhone)) {\n'
            '                            text = PhoneFormat.getInstance().format("+" + vcardPhone);\n'
            '                            phoneNumber = vcardPhone;\n'
            '                        } else if (user != null && !TextUtils.isEmpty(user.phone)) {\n'
            '                            text = PhoneFormat.getInstance().format("+" + user.phone);\n'
            '                            phoneNumber = user.phone;\n'
            '                        } else {'
        )
        if old_phone in text:
            text = text.replace(old_phone, new_phone, 1)

        # 2. Show ID & DC in phoneRow subtitle when enabled
        old_detail = 'detailCell.setTextAndValue(text, LocaleController.getString(isFragmentPhoneNumber ? R.string.AnonymousNumber : R.string.PhoneMobile), false);'
        new_detail = (
            'String _damonLabel = LocaleController.getString(isFragmentPhoneNumber ? R.string.AnonymousNumber : R.string.PhoneMobile);\n'
            '                        String _damonIdDc = org.telegram.owpengram.DamonProfileConfig.formatIdAndDc(userId, user != null && user.photo != null ? user.photo.dc_id : 0, false);\n'
            '                        if (_damonIdDc != null) _damonLabel = _damonLabel + " · " + _damonIdDc;\n'
            '                        detailCell.setTextAndValue(text, _damonLabel, false);'
        )
        if old_detail in text:
            text = text.replace(old_detail, new_detail, 1)

        # 3. Add "Настройки профиля" to ProfileActivity 3-dot menu (otherItem)
        old_menu_anchor = 'otherItem.setContentDescription(LocaleController.getString(R.string.AccDescrMoreOptions));'
        new_menu_anchor = (
            'otherItem.setContentDescription(LocaleController.getString(R.string.AccDescrMoreOptions));\n'
            '        if (myProfile) {\n'
            '            otherItem.addSubItem(9901, R.drawable.msg_settings, "Настройки профиля");\n'
            '        }'
        )
        if old_menu_anchor in text and "9901" not in text:
            text = text.replace(old_menu_anchor, new_menu_anchor, 1)

        old_item_click = '                } else if (id == edit_profile) {'
        new_item_click = (
            '                } else if (id == 9901) {\n'
            '                    if (getParentActivity() != null) {\n'
            '                        org.telegram.owpengram.DamonProfileConfig.showProfileSettingsDialog(getParentActivity(), resourceProvider, () -> {\n'
            '                            if (org.telegram.messenger.SharedConfig.profileNewDesign != newDesign && getParentLayout() != null) {\n'
            '                                presentFragment(new ProfileActivity(getArguments()), true);\n'
            '                                return;\n'
            '                            }\n'
            '                            if (giftsView != null) {\n'
            '                                giftsView.setBubbles(newDesign || org.telegram.owpengram.DamonProfileConfig.isAvatarOrbitEnabled());\n'
            '                                giftsView.update();\n'
            '                            }\n'
            '                            updateAvatarRoundRadius();\n'
            '                            if (avatarImage != null) avatarImage.invalidate();\n'
            '                            updateRowsIds();\n'
            '                            if (listAdapter != null) listAdapter.notifyDataSetChanged();\n'
            '                        });\n'
            '                    }\n'
            '                } else if (id == edit_profile) {'
        )
        if old_item_click in text and "id == 9901" not in text:
            text = text.replace(old_item_click, new_item_click, 1)

        # 4. Always enable 3D avatar orbit bubbles when DamonProfileConfig.isAvatarOrbitEnabled() is true
        old_bubbles = '        giftsView.setBubbles(newDesign);'
        new_bubbles = '        giftsView.setBubbles(newDesign || org.telegram.owpengram.DamonProfileConfig.isAvatarOrbitEnabled());'
        if old_bubbles in text:
            text = text.replace(old_bubbles, new_bubbles, 1)

        # 5. Wire circular newDesign default, avatar corners radius, and glowing circular ring
        text = text.replace(
            '    private final boolean newDesign = SharedConfig.profileNewDesign;',
            '    static { org.telegram.owpengram.DamonProfileConfig.ensureProfileDefaults(); }\n'
            '    private final boolean newDesign = SharedConfig.profileNewDesign;',
            1,
        )
        text = text.replace(
            '        if (!expandPhoto) {\n'
            '            expandPhoto = arguments.getBoolean("expandPhoto", false);',
            '        if (!expandPhoto && org.telegram.owpengram.DamonProfileConfig.getAvatarCornersMode() != 0) {\n'
            '            expandPhoto = arguments.getBoolean("expandPhoto", false);',
            1,
        )
        text = text.replace(
            '            if (expandAvatar()) {\n'
            '                return;\n'
            '            }\n'
            '            openAvatar();',
            '            if (org.telegram.owpengram.DamonProfileConfig.getAvatarCornersMode() != 0 && expandAvatar()) {\n'
            '                return;\n'
            '            }\n'
            '            openAvatar();',
            1,
        )
        old_small_radius = (
            '        if (chatId != 0) {\n'
            '            TLRPC.Chat chatLocal = getMessagesController().getChat(chatId);\n'
            '            if (ChatObject.isForum(chatLocal)) {\n'
            '                return dp(needInsetForStories() ? 24 : 38);\n'
            '            }\n'
            '        }\n'
            '        return dp(50);'
        )
        new_small_radius = (
            '        if (org.telegram.owpengram.DamonProfileConfig.getAvatarCornersMode() == 0) {\n'
            '            return dp(50);\n'
            '        }\n'
            '        if (chatId != 0) {\n'
            '            TLRPC.Chat chatLocal = getMessagesController().getChat(chatId);\n'
            '            if (ChatObject.isForum(chatLocal)) {\n'
            '                return dp(needInsetForStories() ? 24 : 38);\n'
            '            }\n'
            '        }\n'
            '        return dp(org.telegram.owpengram.DamonProfileConfig.getAvatarRadiusDp(50));'
        )
        if old_small_radius in text:
            text = text.replace(old_small_radius, new_small_radius, 1)
        else:
            text = text.replace(
                '        return dp(50);',
                '        return dp(org.telegram.owpengram.DamonProfileConfig.getAvatarRadiusDp(50));',
                1,
            )
        old_avatar_restore = (
            '            if (shouldDrawBlur) {\n'
            '                canvas.translate(inset, inset + thisHeight);\n'
            '                float fraction = !isPulledDown && !blurView.isUsingRenderNode() && avatarsViewPager.getRealPosition() != 0 ? 1f : (1f - blurSizeFraction);\n'
            '                blurView.draw(canvas, this, thisWidth - inset * 2f, thisHeight - inset * 2f, true, fraction, alpha);\n'
            '            }\n\n'
            '            canvas.restore();'
        )
        new_avatar_restore = (
            '            if (shouldDrawBlur) {\n'
            '                canvas.translate(inset, inset + thisHeight);\n'
            '                float fraction = !isPulledDown && !blurView.isUsingRenderNode() && avatarsViewPager.getRealPosition() != 0 ? 1f : (1f - blurSizeFraction);\n'
            '                blurView.draw(canvas, this, thisWidth - inset * 2f, thisHeight - inset * 2f, true, fraction, alpha);\n'
            '            }\n\n'
            '            canvas.restore();\n'
            '            if (r >= AndroidUtilities.dp(36) && blurSizeFraction < 0.15f && !hasStories && org.telegram.owpengram.DamonProfileConfig.getAvatarCornersMode() == 0) {\n'
            '                if (damonRingPaint == null) {\n'
            '                    damonRingPaint = new Paint(Paint.ANTI_ALIAS_FLAG);\n'
            '                    damonRingPaint.setStyle(Paint.Style.STROKE);\n'
            '                }\n'
            '                float fade = 1f - blurSizeFraction / 0.15f;\n'
            '                float cx = getMeasuredWidth() / 2f;\n'
            '                float cy = getMeasuredHeight() / 2f;\n'
            '                float rad = Math.min(cx, cy) - AndroidUtilities.dpf2(1.1f);\n'
            '                damonRingPaint.setStrokeWidth(AndroidUtilities.dpf2(2.0f));\n'
            '                damonRingPaint.setColor(0xFFDC2626);\n'
            '                damonRingPaint.setAlpha((int) (205 * fade));\n'
            '                canvas.drawCircle(cx, cy, rad, damonRingPaint);\n'
            '                damonRingPaint.setStrokeWidth(AndroidUtilities.dpf2(0.8f));\n'
            '                damonRingPaint.setColor(0xFFFFFFFF);\n'
            '                damonRingPaint.setAlpha((int) (75 * fade));\n'
            '                canvas.drawCircle(cx, cy, rad - AndroidUtilities.dpf2(1.4f), damonRingPaint);\n'
            '            }'
        )
        if old_avatar_restore in text:
            text = text.replace(
                '        public int getRoundRadiusForExpand() {',
                '        private Paint damonRingPaint;\n\n        public int getRoundRadiusForExpand() {',
                1,
            )
            text = text.replace(old_avatar_restore, new_avatar_restore, 1)

        old_tvd_name = '                nameTextView.setText(newString);'
        new_tvd_name = (
            '                CharSequence _tvdDisplayName = newString;\n'
            '                if (myProfile) {\n'
            '                    String _tvdTag = org.telegram.owpengram.DamonProfileConfig.getFormattedTvdTag();\n'
            '                    if (!_tvdTag.isEmpty()) {\n'
            '                        _tvdDisplayName = android.text.TextUtils.concat(newString, " · ", _tvdTag);\n'
            '                    }\n'
            '                }\n'
            '                nameTextView.setText(_tvdDisplayName);'
        )
        if old_tvd_name in text and "_tvdDisplayName" not in text:
            text = text.replace(old_tvd_name, new_tvd_name, 1)

        pa.write_text(text, encoding="utf-8")
        print("[OK] ProfileActivity.java hooked with exteraGram profile settings + circular avatar ring + 3D orbit + TVD tag")

    # Enforce true circular avatars in chat list (DialogCell.java)
    dc = root / "TMessagesProj/src/main/java/org/telegram/ui/Cells/DialogCell.java"
    if dc.is_file():
        dtext = dc.read_text(encoding="utf-8")
        if "avatarImage.setRoundRadius(dp(26));" in dtext:
            dtext = dtext.replace("avatarImage.setRoundRadius(dp(26));", "avatarImage.setRoundRadius(dp(28));")
            dc.write_text(dtext, encoding="utf-8")
            print("[OK] DialogCell.java avatars set to true circle dp(28)")

    # Hook SharedMediaLayout default profile tab setting so it actually applies
    sml = root / "TMessagesProj/src/main/java/org/telegram/ui/Components/SharedMediaLayout.java"
    if sml.is_file():
        stext = sml.read_text(encoding="utf-8")
        old_tab_anchor = '        onTabProgress(initialTab);'
        new_tab_anchor = (
            '        int _damonTab = org.telegram.owpengram.DamonProfileConfig.getDefaultProfileTab();\n'
            '        if (_damonTab == 1) {\n'
            '            this.initialTab = TAB_PHOTOVIDEO;\n'
            '        } else if (_damonTab == 2) {\n'
            '            this.initialTab = TAB_FILES;\n'
            '        } else if (_damonTab == 3) {\n'
            '            this.initialTab = TAB_LINKS;\n'
            '        }\n'
            '        onTabProgress(initialTab);'
        )
        if old_tab_anchor in stext and "getDefaultProfileTab()" not in stext:
            sml.write_text(stext.replace(old_tab_anchor, new_tab_anchor, 1), encoding="utf-8")
            print("[OK] SharedMediaLayout.java wired to DamonProfileConfig.getDefaultProfileTab()")

    # Hook into SettingsActivity.java
    sa = root / "TMessagesProj/src/main/java/org/telegram/ui/SettingsActivity.java"
    if sa.is_file():
        text = sa.read_text(encoding="utf-8")
        old_settings_anchor = '        items.add(SettingCell.Factory.of(10, IconBackgroundColors.PURPLE.top, IconBackgroundColors.PURPLE.bottom, R.drawable.settings_language, getString(R.string.SettingsLanguage), LocaleController.getCurrentLanguageName()));'
        new_settings_anchor = (
            old_settings_anchor + '\n'
            '        items.add(SettingCell.Factory.of(901, IconBackgroundColors.RED.top, IconBackgroundColors.RED.bottom, R.drawable.settings_account, "Настройки профиля DamonGram", "Круглый профиль, орбита, скрытие номера, ID/DC, вкладка"));\n'
            '        items.add(SettingCell.Factory.of(902, IconBackgroundColors.PURPLE.top, IconBackgroundColors.PURPLE.bottom, R.drawable.settings_chat, "Тема DamonGram", org.telegram.owpengram.DamonProfileConfig.currentThemeDisplayName()));\n'
            '        items.add(SettingCell.Factory.of(903, IconBackgroundColors.RED.top, IconBackgroundColors.RED.bottom, R.drawable.settings_language, "Вампирский язык", org.telegram.owpengram.DamonProfileConfig.isVampireLanguageEnabled() ? "Вкл (Мистик-Фоллс)" : "Выкл"));\n'
            '        items.add(SettingCell.Factory.of(904, IconBackgroundColors.PURPLE.top, IconBackgroundColors.PURPLE.bottom, R.drawable.settings_account, "Теги Дневники Вампира", org.telegram.owpengram.DamonProfileConfig.getTvdTagSummary()));'
        )
        if old_settings_anchor in text and "Factory.of(901," not in text:
            text = text.replace(old_settings_anchor, new_settings_anchor, 1)

        old_switch_anchor = '            case 10:\n                presentSettingFragment(new LanguageSelectActivity());\n                break;'
        new_switch_anchor = (
            old_switch_anchor + '\n'
            '            case 901:\n'
            '                if (getParentActivity() != null) {\n'
            '                    org.telegram.owpengram.DamonProfileConfig.showProfileSettingsDialog(getParentActivity(), getResourceProvider(), () -> {\n'
            '                        if (listView != null && listView.adapter != null) listView.adapter.update(true);\n'
            '                    });\n'
            '                }\n'
            '                break;\n'
            '            case 902:\n'
            '                if (getParentActivity() != null) {\n'
            '                    org.telegram.owpengram.DamonProfileConfig.showThemePickerDialog(getParentActivity(), getResourceProvider(), () -> {\n'
            '                        if (listView != null && listView.adapter != null) listView.adapter.update(true);\n'
            '                    });\n'
            '                }\n'
            '                break;\n'
            '            case 903:\n'
            '                org.telegram.owpengram.DamonProfileConfig.setVampireLanguageEnabled(!org.telegram.owpengram.DamonProfileConfig.isVampireLanguageEnabled());\n'
            '                if (getParentActivity() != null) {\n'
            '                    android.widget.Toast.makeText(getParentActivity(), org.telegram.owpengram.DamonProfileConfig.isVampireLanguageEnabled() ? "🧛 Вампирский язык: Вкл (Мистик-Фоллс)" : "Вампирский язык: Выкл", android.widget.Toast.LENGTH_SHORT).show();\n'
            '                }\n'
            '                if (listView != null && listView.adapter != null) listView.adapter.update(true);\n'
            '                break;\n'
            '            case 904:\n'
            '                if (getParentActivity() != null) {\n'
            '                    org.telegram.owpengram.DamonProfileConfig.showTvdTagPickerDialog(getParentActivity(), getResourceProvider(), () -> {\n'
            '                        if (listView != null && listView.adapter != null) listView.adapter.update(true);\n'
            '                    });\n'
            '                }\n'
            '                break;'
        )
        if old_switch_anchor in text and "case 901:" not in text:
            text = text.replace(old_switch_anchor, new_switch_anchor, 1)

        sa.write_text(text, encoding="utf-8")
        print("[OK] SettingsActivity.java hooked with DamonGram profile settings, theme switcher, Vampire language & TVD tags")

    lc = root / "TMessagesProj/src/main/java/org/telegram/messenger/LocaleController.java"
    if lc.is_file():
        ltext = lc.read_text(encoding="utf-8")
        old_brand = (
            '        final String brand = OwpengramServers.brandNameForAccount(UserConfig.selectedAccount);\n'
            '        if (brand == null) {\n'
            '            return value;\n'
            '        }\n'
            '        return OwpengramServers.brandAppText(brand, key, res, value, owpengramPaidProductLabelsToBrand());'
        )
        new_brand = (
            '        final String brand = OwpengramServers.brandNameForAccount(UserConfig.selectedAccount);\n'
            '        String out = brand == null ? value : OwpengramServers.brandAppText(brand, key, res, value, owpengramPaidProductLabelsToBrand());\n'
            '        return org.telegram.owpengram.DamonProfileConfig.applyVampireLanguage(key, res, out);'
        )
        if old_brand in ltext and "applyVampireLanguage" not in ltext:
            ltext = ltext.replace(old_brand, new_brand, 1)
            lc.write_text(ltext, encoding="utf-8")
            print("[OK] LocaleController.java hooked with Vampire Language")
        elif "applyVampireLanguage" in ltext:
            print("[OK] LocaleController.java already has Vampire Language hook")
        else:
            print("[WARN] LocaleController.java owpengramBrand anchor not found")


def install_avatar_orbit(root: Path) -> None:
    """Enable 3D orbiting bubbles around the profile avatar (ProfileGiftsView + SharedConfig.profileNewDesign)."""
    sc = root / "TMessagesProj/src/main/java/org/telegram/messenger/SharedConfig.java"
    if sc.is_file():
        text = sc.read_text(encoding="utf-8")
        text = text.replace(
            "    public static boolean profileNewDesign = false;",
            "    public static boolean profileNewDesign = true;",
            1,
        )
        text = text.replace(
            '            profileNewDesign = preferences.getBoolean("profileNewDesign", false);',
            '            profileNewDesign = preferences.getBoolean("profileNewDesign", true);',
            1,
        )
        sc.write_text(text, encoding="utf-8")
        print("[OK] SharedConfig.profileNewDesign enabled by default")

    pgv = root / "TMessagesProj/src/main/java/org/telegram/ui/Stars/ProfileGiftsView.java"
    if pgv.is_file():
        text = pgv.read_text(encoding="utf-8")

        # 1. Null-safe emojiDrawable lifecycle hooks
        text = text.replace(
            "        for (Gift gift : gifts) {\n            gift.emojiDrawable.addView(this);\n        }",
            "        for (Gift gift : gifts) {\n            if (gift.emojiDrawable != null) gift.emojiDrawable.addView(this);\n        }",
        )
        text = text.replace(
            "        for (Gift gift : gifts) {\n            gift.emojiDrawable.removeView(this);\n        }",
            "        for (Gift gift : gifts) {\n            if (gift.emojiDrawable != null) gift.emojiDrawable.removeView(this);\n        }",
        )
        text = text.replace(
            "                if (isAttachedToWindow()) {\n                    g.emojiDrawable.addView(this);\n                }",
            "                if (isAttachedToWindow() && g.emojiDrawable != null) {\n                    g.emojiDrawable.addView(this);\n                }",
        )
        text = text.replace(
            "            if (newGift == null) {\n                g.emojiDrawable.removeView(this);\n                g.emojiDrawable = null;",
            "            if (newGift == null) {\n                if (g.emojiDrawable != null) g.emojiDrawable.removeView(this);\n                g.emojiDrawable = null;",
        )

        # 2. Add fallbackSymbol support + decorative Gift constructor
        old_gift_fields = "        public final String slug;\n        private StarsReactionsSheet.Particles particles;"
        new_gift_fields = (
            "        public final String slug;\n"
            "        public final String fallbackSymbol;\n"
            "        private StarsReactionsSheet.Particles particles;"
        )
        assert old_gift_fields in text
        text = text.replace(old_gift_fields, new_gift_fields, 1)

        text = text.replace(
            "            slug = gift.slug;\n            initParticles();",
            "            slug = gift.slug;\n            fallbackSymbol = null;\n            initParticles();",
            1,
        )
        text = text.replace(
            "            slug = status.slug;\n            initParticles();",
            "            slug = status.slug;\n            fallbackSymbol = null;\n            initParticles();",
            1,
        )

        old_init_particles = "        private void initParticles() {"
        new_init_particles = (
            "        public Gift(long id, int color, int edgeColor, String fallbackSymbol) {\n"
            "            this.id = id;\n"
            "            this.document = null;\n"
            "            this.documentId = 0;\n"
            "            this.color = color;\n"
            "            this.edgeColor = edgeColor;\n"
            "            this.slug = null;\n"
            "            this.fallbackSymbol = fallbackSymbol;\n"
            "            initParticles();\n"
            "        }\n\n"
            "        private void initParticles() {"
        )
        text = text.replace(old_init_particles, new_init_particles, 1)

        # 3. Render fallbackSymbol inside draw() and drawBubble() when emojiDrawable is null
        old_draw_emoji = (
            "            if (emojiDrawable != null) {\n"
            "                final int sz = dp(24);\n"
            "                emojiDrawable.setBounds(-sz / 2, -sz / 2, sz / 2, sz / 2);\n"
            "                emojiDrawable.setAlpha((int) (0xFF * alpha));\n"
            "                emojiDrawable.draw(canvas);\n"
            "            }"
        )
        new_draw_emoji = (
            old_draw_emoji + "\n"
            "            else if (fallbackSymbol != null) {\n"
            "                drawOrbitSymbol(canvas, fallbackSymbol, dp(18), alpha);\n"
            "            }"
        )
        text = text.replace(old_draw_emoji, new_draw_emoji, 1)

        old_bubble_emoji = (
            "            if (emojiDrawable != null) {\n"
            "                final int sz = dp(BUBBLE_GIFT);\n"
            "                emojiDrawable.setBounds(-sz / 2, -sz / 2, sz / 2, sz / 2);\n"
            "                emojiDrawable.setAlpha((int) (0xFF * bubbleAlpha));\n"
            "                emojiDrawable.draw(canvas);\n"
            "            }"
        )
        new_bubble_emoji = (
            old_bubble_emoji + "\n"
            "            else if (fallbackSymbol != null) {\n"
            "                drawOrbitSymbol(canvas, fallbackSymbol, dp(19), bubbleAlpha);\n"
            "            }"
        )
        text = text.replace(old_bubble_emoji, new_bubble_emoji, 1)

        # 4. Keep 3D orbit bubbles exclusively for real pinned NFT gifts (no fake bubbles on empty accounts)

        old_make_emoji = (
            "                if (g.document != null) {\n"
            "                    g.emojiDrawable = AnimatedEmojiDrawable.make(currentAccount, AnimatedEmojiDrawable.CACHE_TYPE_MESSAGES, g.document);\n"
            "                } else {\n"
            "                    g.emojiDrawable = AnimatedEmojiDrawable.make(currentAccount, AnimatedEmojiDrawable.CACHE_TYPE_MESSAGES, g.documentId);\n"
            "                }"
        )
        new_make_emoji = (
            "                if (g.document != null) {\n"
            "                    g.emojiDrawable = AnimatedEmojiDrawable.make(currentAccount, AnimatedEmojiDrawable.CACHE_TYPE_MESSAGES, g.document);\n"
            "                } else if (g.documentId != 0) {\n"
            "                    g.emojiDrawable = AnimatedEmojiDrawable.make(currentAccount, AnimatedEmojiDrawable.CACHE_TYPE_MESSAGES, g.documentId);\n"
            "                }"
        )
        assert old_make_emoji in text
        text = text.replace(old_make_emoji, new_make_emoji, 1)

        # 5. Keep orbit smoothly rotating when DamonGram Avatar Orbit is enabled
        text = text.replace(
            "        if (!front && (LiteMode.isEnabled(LiteMode.FLAG_PARTICLES) || spinVelocity != 0 || spinDragging)) {",
            "        if (!front && (LiteMode.isEnabled(LiteMode.FLAG_PARTICLES) || org.telegram.owpengram.DamonProfileConfig.isAvatarOrbitEnabled() || spinVelocity != 0 || spinDragging)) {",
            1,
        )
        text = text.replace(
            "        final boolean moving = LiteMode.isEnabled(LiteMode.FLAG_PARTICLES);",
            "        final boolean moving = LiteMode.isEnabled(LiteMode.FLAG_PARTICLES) || org.telegram.owpengram.DamonProfileConfig.isAvatarOrbitEnabled();",
            1,
        )

        # 6. Safe click + drawOrbitSymbol helper
        old_click = (
            "    public void onGiftClick(Gift gift) {\n"
            "        Browser.openUrl(getContext(), \"https://t.me/nft/\" + gift.slug);\n"
            "    }"
        )
        new_click = (
            "    private Paint orbitSymbolPaint;\n\n"
            "    private void drawOrbitSymbol(Canvas canvas, String symbol, float textSizePx, float alpha) {\n"
            "        if (orbitSymbolPaint == null) {\n"
            "            orbitSymbolPaint = new Paint(Paint.ANTI_ALIAS_FLAG);\n"
            "            orbitSymbolPaint.setTextAlign(Paint.Align.CENTER);\n"
            "            orbitSymbolPaint.setColor(0xFFFFFFFF);\n"
            "        }\n"
            "        orbitSymbolPaint.setTextSize(textSizePx);\n"
            "        orbitSymbolPaint.setAlpha((int) (0xFF * Math.max(0f, Math.min(1f, alpha))));\n"
            "        final Paint.FontMetrics fm = orbitSymbolPaint.getFontMetrics();\n"
            "        final float baseline = -(fm.ascent + fm.descent) * 0.5f;\n"
            "        canvas.drawText(symbol, 0f, baseline, orbitSymbolPaint);\n"
            "    }\n\n"
            "    public void onGiftClick(Gift gift) {\n"
            "        if (gift.slug == null || gift.slug.isEmpty()) {\n"
            "            return;\n"
            "        }\n"
            "        Browser.openUrl(getContext(), \"https://t.me/nft/\" + gift.slug);\n"
            "    }"
        )
        assert old_click in text
        text = text.replace(old_click, new_click, 1)

        pgv.write_text(text, encoding="utf-8")
        print("[OK] ProfileGiftsView.java upgraded with 3D DamonGram avatar orbit bubbles")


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
                flags=re.I,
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
        upstream_rsa_block = (
            '    static final String OWPENGRAM_RSA_KEY =\n'
            '        "-----BEGIN RSA PUBLIC KEY-----\\n" +\n'
            '        "MIIBCgKCAQEAxUi0fsjiop7kTI+c+ATHwIs+XPcircj9WL/tNASH45/phiIvxhPU\\n" +\n'
            '        "z4T6OgUfDVpQEC8SWCuq77aZAhnpZ0rfQ+h6vEv7X970wIAPT/hbyzekyWEFmH5Q\\n" +\n'
            '        "RxSPrOMKF/V0wuTOVJcoHZW5r5cK7xsVe/otdYdOgt67kITS7pqoO1BlstRuOEHL\\n" +\n'
            '        "jhaJ/40dXocrWpDQlJP2TZFwk5JF1Pbx/2mLr/asQapc/qbQP82b+iDLW8QIBT0f\\n" +\n'
            '        "+xi4Js4k7Qo9kZSuUHUCDzmJt6Z0USBxxp/tSZRVjWRaT9ORDrdyfb/mKFSt9BtC\\n" +\n'
            '        "B5VRJ1e0q7P/9/w21T0p9uV3eNXhnPnLFQIDAQAB\\n" +\n'
            '        "-----END RSA PUBLIC KEY-----";'
        )
        damon_rsa_block = (
            '    static final String OWPENGRAM_RSA_KEY =\n'
            '        "-----BEGIN RSA PUBLIC KEY-----\\n" +\n'
            '        "MIIBCgKCAQEA30KKyCjz/0A2ecx2GBl1IpWdwa4Kp9i1Z/OjP86uZfT2fgB/80j7\\n" +\n'
            '        "4NL6JewE8VuLhnHy82QOZe3PUGolpzgOFVLarkE3ddGIafe5Dkrv7f1lJN40SVB9\\n" +\n'
            '        "t3q2mxTm2lR2uYQEuuCZaUiOrIl9alWzHSwuOgqqGZirre6Qe/eifLGSeqW4NYi+\\n" +\n'
            '        "zaAt0DzebCWEiGlndPWBvUXsukvu0C+Ro820ytOwsVRKp6xx1qNJAav9yeu54l5d\\n" +\n'
            '        "9nXojMVwJlw8TTXdk+5MoswIqOD1UyUHyaG6sG4bYSS6FAnpU/KepOrl9NGGaa3H\\n" +\n'
            '        "KCIb+Qtiq3BrzKvnSQ/3UI8l0PifRiFeewIDAQAB\\n" +\n'
            '        "-----END RSA PUBLIC KEY-----";'
        )
        text = text.replace(upstream_rsa_block, damon_rsa_block)
        text = text.replace(
            '        s.multiDc            = false;\n        s.mainDcId           = 1;',
            '        s.multiDc            = false;\n        s.mainDcId           = 2;',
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
        if "DAMON_ENDPOINT_URL" not in text:
            live_helpers = '''
    private static final String KEY_LIVE_HOST = "live_damon_host";
    private static final String KEY_LIVE_PORT = "live_damon_port";
    private static final String DAMON_ENDPOINT_URL = "https://oprygram-server.onrender.com/api/damongram-endpoint";
    private static volatile long lastEndpointRefreshMs = 0L;
    private static volatile boolean endpointRefreshRunning = false;

    private static String getLiveHost() {
        try {
            String h = getPrefs().getString(KEY_LIVE_HOST, DEFAULT_HOST);
            return TextUtils.isEmpty(h) ? DEFAULT_HOST : h.trim();
        } catch (Throwable ignored) {
            return DEFAULT_HOST;
        }
    }

    private static int getLivePort() {
        try {
            int p = getPrefs().getInt(KEY_LIVE_PORT, DEFAULT_PORT);
            return (p > 0 && p <= 65535) ? p : DEFAULT_PORT;
        } catch (Throwable ignored) {
            return DEFAULT_PORT;
        }
    }

    public static void refreshLiveEndpointAsync(boolean force) {
        long now = System.currentTimeMillis();
        if (!force && (endpointRefreshRunning || (now - lastEndpointRefreshMs) < 20_000L)) {
            return;
        }
        endpointRefreshRunning = true;
        lastEndpointRefreshMs = now;
        new Thread(() -> {
            java.net.HttpURLConnection conn = null;
            try {
                java.net.URL url = new java.net.URL(DAMON_ENDPOINT_URL);
                conn = (java.net.HttpURLConnection) url.openConnection();
                conn.setConnectTimeout(4500);
                conn.setReadTimeout(4500);
                conn.setRequestMethod("GET");
                conn.setRequestProperty("Cache-Control", "no-cache");
                if (conn.getResponseCode() == 200) {
                    java.io.BufferedReader br = new java.io.BufferedReader(
                        new java.io.InputStreamReader(conn.getInputStream(), "UTF-8")
                    );
                    StringBuilder sb = new StringBuilder();
                    String line;
                    while ((line = br.readLine()) != null) sb.append(line);
                    br.close();
                    JSONObject obj = new JSONObject(sb.toString());
                    String newHost = obj.optString("host", "").trim();
                    int newPort = obj.optInt("port", 0);
                    if (!TextUtils.isEmpty(newHost) && newPort > 0 && newPort <= 65535) {
                        String curHost = getLiveHost();
                        int curPort = getLivePort();
                        if (!newHost.equals(curHost) || newPort != curPort) {
                            getPrefs().edit()
                                .putString(KEY_LIVE_HOST, newHost)
                                .putInt(KEY_LIVE_PORT, newPort)
                                .apply();
                            List<OwpengramServer> customs = loadCustomServers();
                            boolean customChanged = false;
                            for (OwpengramServer cs : customs) {
                                if (!cs.isTelegram && (!newHost.equals(cs.host) || cs.port != newPort)) {
                                    cs.host = newHost;
                                    cs.port = newPort;
                                    cs.mainDcId = 2;
                                    cs.rsaPublicKey = OWPENGRAM_RSA_KEY;
                                    cs.rsaKeyFingerprint = OWPENGRAM_RSA_FINGERPRINT;
                                    customChanged = true;
                                }
                            }
                            if (customChanged) {
                                saveCustomServers(customs);
                            }
                            AndroidUtilities.runOnUIThread(() -> {
                                OwpengramServer updated = owpengramServer();
                                for (int a = 0; a < UserConfig.MAX_ACCOUNT_COUNT; a++) {
                                    String sid = getServerIdForAccount(a);
                                    if (ID_OWPENGRAM.equals(sid)) {
                                        applyServerToAccount(updated, a, false);
                                    } else if (sid != null) {
                                        OwpengramServer bound = getServerById(sid);
                                        if (bound != null && !bound.isTelegram) {
                                            applyServerToAccount(bound, a, false);
                                        }
                                    }
                                }
                            });
                        }
                    }
                }
            } catch (Throwable ignored) {
            } finally {
                endpointRefreshRunning = false;
                if (conn != null) {
                    try { conn.disconnect(); } catch (Throwable ignored) {}
                }
            }
        }, "DamonEndpointSync").start();
    }
'''
            text = text.replace(
                "    private static final String DEFAULT_HOST =",
                live_helpers + "\n    private static final String DEFAULT_HOST =",
            )
            text = text.replace(
                "        s.host               = DEFAULT_HOST;\n        s.port               = DEFAULT_PORT;",
                "        s.host               = getLiveHost();\n        s.port               = getLivePort();",
            )
            text = text.replace(
                "    public static void applyStoredServerToAccount(int accountNum) {\n",
                "    public static void applyStoredServerToAccount(int accountNum) {\n        refreshLiveEndpointAsync(false);\n",
            )
        return text

    patch_file(
        root / "TMessagesProj/src/main/java/org/telegram/owpengram/OwpengramServers.java",
        patch_servers,
    )

    patch_file(
        root / "TMessagesProj/src/main/java/org/telegram/messenger/ApplicationLoader.java",
        lambda t: (
            t.replace(
                "SimBindController.onAppForeground();",
                "SimBindController.onAppForeground();\n                    OwpengramServers.refreshLiveEndpointAsync(false);",
            ).replace(
                "            OwpengramServers.applyStoredServerToAccount(a);\n",
                "            OwpengramServers.applyStoredServerToAccount(a);\n            if (a == 0) OwpengramServers.refreshLiveEndpointAsync(true);\n",
            )
            if "OwpengramServers.refreshLiveEndpointAsync" not in t
            else t
        ),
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

    # 9. DamonGram 3 themes (Red/White/Black) + Russian default + exteraGram profile settings + 3D avatar orbit + no-Telegram public server
    apply_damongram_theme(root)
    apply_russian_default(root)
    install_damon_profile_settings(root)
    install_avatar_orbit(root)
    remove_telegram_and_enforce_damongram(root)
    apply_vampire_wallpaper(root)

    print(f"[DONE] DamonGram rebrand complete: app={APP_NAME}, handle=@{APP_HANDLE}, package={APP_PACKAGE}, arm64_only={ARM64_ONLY}, build={BUILD_NUM}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
