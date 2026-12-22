#!/usr/bin/env python3
"""아이폰 앱 제출 전 자동 점검 (App Store 거절·업로드 오류 예방).

실제로 겪은 거절과 빌드 오류를 규칙으로 만든 도구다. 추가 설치 없이 Python 3.9 이상이면 돌아간다
(PyYAML이 있으면 codemagic.yaml·project.yml을 더 자세히 본다).

  python3 ios_preflight.py [프로젝트 폴더]      # 소스 점검: 빌드 전에 (몇 초)
  python3 ios_preflight.py --ipa 앱.ipa         # 완성된 앱 점검: 업로드 전에. Apple이 보는 것과 같은 파일을 본다

✗ 오류가 하나라도 있으면 종료 코드 1 → 빌드가 멈추고 App Store Connect에 올라가지 않는다.
⚠ 주의는 멈추지 않는다. 사람이 한 번 보고 판단한다.
"""
import argparse
import json
import os
import plistlib
import re
import struct
import sys
import zipfile
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

MIN_SDK = 26  # 2026-04-28부터 iOS 26 SDK(Xcode 26) 이상: developer.apple.com/news/upcoming-requirements
SKIP_DIRS = {".git", "node_modules", "Pods", "build", "dist", "DerivedData", ".build", "vendor", ".claude",
             "Tests", "tests", "test", "docs", "design", ".expo", "SourcePackages"}

errors, warnings, passed = [], [], []


def err(where, what, fix):
    errors.append((str(where), what, fix))


def warn(where, what, fix):
    warnings.append((str(where), what, fix))


def ok(what):
    passed.append(what)


# ---------- 권한 안내 문구 ----------
PURPOSE_KEY = re.compile(r"^NS\w+UsageDescription$")
PLACEHOLDER = re.compile(r"\b(todo|tbd|fixme|lorem|placeholder|xxx+|your (text|description|reason))\b|설명을? ?(입력|적)|\$\(NS", re.I)
GENERIC = re.compile(
    r"^(this app|the app|app|we|allow|\$\(PRODUCT_NAME\)|[\w ]{1,30}?)\s*"
    r"(needs?|requires?|wants?|would like|uses?|to)\s+(to )?(access|use)?\s*(to )?(your |the )?"
    r"(camera|microphone|photos?|photo library|contacts|location|calendar|face id)( access)?\.?$", re.I)


def weight(text):
    """한글·한자·가나는 한 글자에 뜻이 더 많으므로 2.5배로 센다."""
    return sum(2.5 if ord(c) > 0x2E80 else 1 for c in text)


def purpose_problem(key, value):
    v = (value or "").strip()
    if not v:
        return "문구가 비어 있음"
    if v == key or PURPOSE_KEY.match(v):
        return f'문구 대신 항목 이름("{v}")이 그대로 들어 있음'
    if PLACEHOLDER.search(v):
        return f'임시 글이 들어 있음: "{v}"'
    if GENERIC.match(v) or re.match(r"^Allow \$\(PRODUCT_NAME\) to ", v):
        return f'무엇에 쓰는지 없는 문구: "{v}"'
    if weight(v) < 24:
        return f'너무 짧은 문구: "{v}"'
    return None


def check_purpose(where, key, value, lang=""):
    problem = purpose_problem(key, value)
    if problem:
        err(where, f"권한 문구 {key}{f' ({lang})' if lang else ''}: {problem}",
            "앱 이름 + 무엇에 쓰는지 + 예시를 쓴다. 예: \"OO uses the camera to photograph receipts. For example, ...\" "
            "그 권한을 안 쓰면 항목과 코드를 지운다. (Apple 5.1.1(ii))")
    return not problem


def parse_strings(data):
    """InfoPlist.strings: 완성된 앱에서는 plist, 소스에서는 "키" = "값"; 형식."""
    try:
        return plistlib.loads(data)
    except Exception:
        pass
    for enc in ("utf-8-sig", "utf-16"):
        try:
            text = data.decode(enc)
            break
        except UnicodeError:
            continue
    else:
        return {}
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return {k: v for k, v in re.findall(r'^\s*"?([\w.]+)"?\s*=\s*"((?:[^"\\]|\\.)*)"\s*;', text, re.M)}


# ---------- 소스 점검 ----------
API_NEEDS = [  # (코드에서 찾는 것, 필요한 권한 항목들 중 하나)
    (r"\bAVCaptureDevice\b|\bDataScannerViewController\b|\bVNDocumentCameraViewController\b|sourceType\s*=\s*\.camera", ["NSCameraUsageDescription"]),
    (r"\bUIImageWriteToSavedPhotosAlbum\b|requestAuthorization\(for:\s*\.addOnly|PHAssetChangeRequest\.creationRequest",
     ["NSPhotoLibraryAddUsageDescription", "NSPhotoLibraryUsageDescription"]),
    (r"requestAuthorization\(for:\s*\.readWrite|PHAsset\.fetchAssets", ["NSPhotoLibraryUsageDescription"]),
    (r"\bCLLocationManager\b", ["NSLocationWhenInUseUsageDescription", "NSLocationAlwaysAndWhenInUseUsageDescription"]),
    (r"\bSFSpeechRecognizer\b", ["NSSpeechRecognitionUsageDescription"]),
    (r"requestRecordPermission|\bAVAudioRecorder\b", ["NSMicrophoneUsageDescription"]),
    (r"\bLAContext\b|\.biometryCurrentSet\b|\.biometryAny\b", ["NSFaceIDUsageDescription"]),
    (r"\bATTrackingManager\b", ["NSUserTrackingUsageDescription"]),
    (r"\bCNContactStore\b", ["NSContactsUsageDescription"]),
    (r"\bEKEventStore\b", ["NSCalendarsFullAccessUsageDescription", "NSCalendarsWriteOnlyAccessUsageDescription", "NSCalendarsUsageDescription", "NSRemindersFullAccessUsageDescription"]),
    (r"\bHKHealthStore\b", ["NSHealthShareUsageDescription", "NSHealthUpdateUsageDescription"]),
    (r"\bCMMotionActivityManager\b|\bCMPedometer\b", ["NSMotionUsageDescription"]),
]
PLUGIN_NEEDS = {
    "@capacitor/camera": ["NSCameraUsageDescription"],
    "@capacitor/geolocation": ["NSLocationWhenInUseUsageDescription"],
    "@capacitor-mlkit/barcode-scanning": ["NSCameraUsageDescription"],
    "@aparajita/capacitor-biometric-auth": ["NSFaceIDUsageDescription"],
    "capacitor-native-biometric": ["NSFaceIDUsageDescription"],
}
EXPO_NEEDS = {  # Expo 플러그인은 문구를 안 정하면 "Allow $(PRODUCT_NAME) to access ..." 기본 문구를 넣는다
    "expo-camera": ["cameraPermission"],
    "expo-image-picker": ["photosPermission"],
    "expo-media-library": ["photosPermission", "savePhotosPermission"],
    "expo-location": ["locationWhenInUsePermission", "locationAlwaysAndWhenInUsePermission"],
    "expo-contacts": ["contactsPermission"],
    "expo-calendar": ["calendarPermission"],
    "expo-tracking-transparency": ["userTrackingPermission"],
}
REASON_APIS = {
    "NSPrivacyAccessedAPICategoryUserDefaults": r"\bUserDefaults\b|@AppStorage\b",
    "NSPrivacyAccessedAPICategoryFileTimestamp": r"\bcontentModificationDate(Key)?\b|\bcreationDateKey\b|\battributesOfItem\b|\.modificationDate\b",
    "NSPrivacyAccessedAPICategorySystemBootTime": r"\bsystemUptime\b|\bmach_absolute_time\b",
    "NSPrivacyAccessedAPICategoryDiskSpace": r"\bvolumeAvailableCapacity\w*|\bsystemFreeSize\b|\bstatfs\b",
    "NSPrivacyAccessedAPICategoryActiveKeyboards": r"\bactiveInputModes\b",
}
REASON_CODES = {  # 분류마다 쓸 수 있는 이유 코드가 다르다
    "NSPrivacyAccessedAPICategoryUserDefaults": {"CA92.1", "1C8F.1", "C56D.1", "AC6B.1"},
    "NSPrivacyAccessedAPICategoryFileTimestamp": {"DDA9.1", "C617.1", "3B52.1", "0A2A.1"},
    "NSPrivacyAccessedAPICategorySystemBootTime": {"35F9.1", "8FFB.1", "3D61.1"},
    "NSPrivacyAccessedAPICategoryDiskSpace": {"85F4.1", "E174.1", "7D9E.1", "B728.1"},
    "NSPrivacyAccessedAPICategoryActiveKeyboards": {"3EC4.1", "54BD.1"},
}


def walk(root):
    stack = [root]
    while stack:
        for p in sorted(stack.pop().iterdir()):
            if p.is_dir() and not p.is_symlink():
                if p.name not in SKIP_DIRS:
                    stack.append(p)
            elif p.is_file():
                yield p


def read(p):
    return p.read_text(encoding="utf-8", errors="replace")


def swift_code(p):
    text = re.sub(r"/\*.*?\*/", "", read(p), flags=re.S)
    return re.sub(r"(?<!:)//.*", "", text)


def load_plist(p, rel):
    try:
        return plistlib.loads(p.read_bytes())
    except Exception as e:
        err(rel, f"파일 형식이 깨짐: {e}", "XML 형식을 고친다.")
        return None


def load_yaml(p, rel):
    if yaml is None:
        return None
    try:
        return yaml.safe_load(read(p))
    except yaml.YAMLError as e:
        err(rel, f"YAML 형식 오류: {str(e).splitlines()[0]}", "들여쓰기와 따옴표를 고친다. 이대로면 빌드가 시작되지 않는다.")
        return None


def check_privacy_manifest(where, data):
    """돌려주는 값: 이유를 적어 둔 API 분류들."""
    if data.get("NSPrivacyTracking") is True and not data.get("NSPrivacyTrackingDomains"):
        err(where, "NSPrivacyTracking이 true인데 추적 주소가 비어 있음 (ITMS-91064)",
            "추적 주소를 1개 이상 적거나 NSPrivacyTracking·NSPrivacyTrackingDomains를 둘 다 지운다.")
    declared = set()
    for item in data.get("NSPrivacyAccessedAPITypes", []):
        name = item.get("NSPrivacyAccessedAPIType", "?")
        reasons = item.get("NSPrivacyAccessedAPITypeReasons") or []
        if reasons and set(reasons) <= REASON_CODES.get(name, set()):
            declared.add(name)
        else:
            err(where, f"{name}의 사용 이유 코드가 없거나 잘못됨 (ITMS-91055)", f"이 분류에 맞는 코드를 넣는다: {', '.join(sorted(REASON_CODES.get(name, []))) or '분류 이름부터 확인'}")
    return declared


def png_info(p):
    data = p.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    w, h, _, color = struct.unpack(">IIBB", data[16:26])
    return w, h, color in (4, 6) or b"tRNS" in data[:4096]


def check_icons(root, files):
    sets = [p for p in files if p.name == "Contents.json" and p.parent.suffix == ".appiconset"]
    for c in sets:
        rel = c.parent.relative_to(root)
        try:
            images = json.loads(read(c)).get("images", [])
        except json.JSONDecodeError:
            err(rel, "앱 아이콘 Contents.json이 깨짐", "JSON을 고친다.")
            continue
        names = [i["filename"] for i in images if i.get("filename")]
        if not names:
            err(rel, "앱 아이콘 그림이 지정되지 않음 (ITMS-90022)", "1024×1024 PNG를 넣는다.")
        good = bool(names)
        for i in images:
            if not i.get("filename"):
                continue
            f = c.parent / i["filename"]
            if not f.exists():
                err(rel, f"아이콘 파일 없음: {f.name}", "파일을 넣거나 Contents.json을 고친다.")
                good = False
                continue
            info = png_info(f)
            if info and i.get("size") == "1024x1024":
                w, h, alpha = info
                if (w, h) != (1024, 1024):
                    err(rel, f"{f.name} 크기가 {w}×{h}", "1024×1024로 만든다.")
                    good = False
                dark = any(a.get("value") in ("dark", "tinted") for a in i.get("appearances", []))
                if alpha and not dark:
                    err(rel, f"{f.name}에 투명 정보(알파)가 있음 (ITMS-90717)", "투명 정보를 없앤 PNG로 다시 저장한다.")
                    good = False
        if good:
            ok(f"앱 아이콘 ({rel})")


def check_ipad(where, plist):
    portrait_only = len(plist.get("UISupportedInterfaceOrientations~ipad") or plist.get("UISupportedInterfaceOrientations") or []) < 4
    if portrait_only and not plist.get("UIRequiresFullScreen"):
        err(where, "iPad를 지원하는데 iPad 화면 방향 4개가 다 없음 (ITMS-90474)",
            "아이폰 전용이면 앱 타깃의 TARGETED_DEVICE_FAMILY를 \"1\"로, 아니면 UISupportedInterfaceOrientations~ipad에 4방향을 넣는다.")
    warn(where, "iPad 지원이 켜져 있음", "iPad 13형 스크린샷이 필요하고 심사도 iPad로 한다. 아이폰 전용이면 앱 타깃의 TARGETED_DEVICE_FAMILY를 \"1\"로 한다.")


def check_app_plist(where, plist):
    if "ITSAppUsesNonExemptEncryption" not in plist:
        warn(where, "암호화 사용 여부(ITSAppUsesNonExemptEncryption)가 없음", "HTTPS만 쓰면 false로 넣는다. 없으면 올릴 때마다 질문이 떠서 빌드가 멈춰 있다.")
    if not ({"UILaunchScreen", "UILaunchStoryboardName", "UILaunchScreens"} & plist.keys()):
        err(where, "시작 화면 설정이 없음 (ITMS-90475)", "UILaunchScreen을 넣는다.")


def yml_purposes(text):
    found = {}
    for key, value in re.findall(r"^\s*(?:INFOPLIST_KEY_)?(NS\w+UsageDescription):[ \t]*(.*?)[ \t]*$", text, re.M):
        if value[:1] in "\"'" and value[-1:] == value[:1]:
            value = value[1:-1]
        found[key] = value
    return found


def check_source(root):
    files = list(walk(root))
    rel = lambda p: p.relative_to(root)
    purposes = {}      # 항목 → 처음 찾은 곳
    apps = 0           # iOS 앱 설정 수
    generated = False  # XcodeGen 사용

    # 1) Info.plist
    for p in files:
        if p.name.endswith("Info.plist"):
            d = load_plist(p, rel(p))
            if d is None:
                continue
            for k, v in d.items():
                if PURPOSE_KEY.match(k):
                    if "NSExtension" not in d:  # 위젯·공유 확장의 문구는 앱에 쓰이지 않는다
                        purposes[k] = rel(p)
                    check_purpose(rel(p), k, v)
            if d.get("CFBundlePackageType") in ("APPL", "$(PRODUCT_BUNDLE_PACKAGE_TYPE)") and "NSExtension" not in d and not d.get("WKApplication"):
                apps += 1
                check_app_plist(rel(p), d)

    # 2) Xcode 프로젝트
    for p in files:
        if p.name == "project.pbxproj":
            text = read(p)
            for k, v in set(re.findall(r'INFOPLIST_KEY_(NS\w+UsageDescription) = "?(.*?)"?;', text)):
                purposes[k] = rel(p)
                check_purpose(rel(p), k, v)
            if "com.apple.product-type.application\"" in text and "GENERATE_INFOPLIST_FILE = YES" in text:
                apps += 1  # Info.plist 파일 없이 Xcode가 만드는 앱
            folder = p.parent.parent
            for f in files:
                if folder in f.parents and f.name in ("PrivacyInfo.xcprivacy", "InfoPlist.strings", "InfoPlist.xcstrings") \
                        and f.name not in text and "PBXFileSystemSynchronizedRootGroup" not in text:
                    err(rel(f), "파일은 있지만 Xcode 프로젝트에 들어 있지 않음", "project.pbxproj의 Resources에 추가한다. 안 하면 앱에 포함되지 않는다.")
            families = set(re.findall(r'TARGETED_DEVICE_FAMILY = "?([\d,]+)"?;', text))
            if any("2" in f for f in families):
                for f in files:
                    if f.name == "Info.plist" and folder in f.parents:
                        d = load_plist(f, rel(f))
                        if d and d.get("CFBundlePackageType") == "APPL":
                            check_ipad(rel(f), d)

    # 3) XcodeGen project.yml
    for p in files:
        if p.name == "project.yml" and "targets:" in read(p):
            generated = True
            spec = load_yaml(p, rel(p))
            app_keys = None  # 앱 타깃에 적힌 항목만 앱의 문구로 친다
            if spec:
                app_keys = set(re.findall(r"NS\w+UsageDescription", json.dumps(
                    [t for t in (spec.get("targets") or {}).values() if t.get("type") == "application"] + [spec.get("settings")], default=str)))
            for k, v in yml_purposes(read(p)).items():
                if app_keys is None or k in app_keys:
                    purposes[k] = rel(p)
                check_purpose(rel(p), k, v)
            for name, t in ((spec or {}).get("targets") or {}).items():
                if t.get("type") != "application" or t.get("platform") != "iOS":
                    continue
                apps += 1
                props = ((t.get("info") or {}).get("properties")) or {}
                if props:
                    check_app_plist(f"{rel(p)} ({name})", props)
                base = ((t.get("settings") or {}).get("base")) or t.get("settings") or {}
                family = base.get("TARGETED_DEVICE_FAMILY")
                if family is None:
                    err(f"{rel(p)} ({name})", "앱 타깃에 TARGETED_DEVICE_FAMILY가 없음",
                        "타깃의 settings에 직접 쓴다. XcodeGen은 프로젝트 전체 설정을 무시하고 iPad까지 켠다 (Baton Note 빌드 2에서 겪음).")
                elif "2" in str(family) and props:
                    check_ipad(f"{rel(p)} ({name})", props)

    # 4) 번역된 권한 문구
    for p in files:
        if p.name == "InfoPlist.strings":
            for k, v in parse_strings(p.read_bytes()).items():
                if PURPOSE_KEY.match(k):
                    check_purpose(rel(p), k, v, p.parent.stem)
        elif p.name == "InfoPlist.xcstrings":
            try:
                cat = json.loads(read(p))
            except json.JSONDecodeError as e:
                err(rel(p), f"파일 형식이 깨짐: {e}", "JSON을 고친다.")
                continue
            source = cat.get("sourceLanguage", "en")
            langs = {l for s in cat.get("strings", {}).values() for l in s.get("localizations", {})} | {source}
            for k, s in cat.get("strings", {}).items():
                if not PURPOSE_KEY.match(k):
                    continue
                loc = s.get("localizations", {})
                for lang in sorted(langs):
                    value = (loc.get(lang) or {}).get("stringUnit", {}).get("value")
                    if value is None and lang == source:
                        err(rel(p), f"권한 문구 {k}: 기본 언어({source}) 문구가 없음",
                            f"localizations에 \"{source}\"를 넣는다. 없으면 {source} 화면에 항목 이름이 그대로 나와 거절된다 (베이비 로그 1.0 거절 원인).")
                    elif value is None:
                        warn(rel(p), f"권한 문구 {k}: {lang} 번역이 없음", "번역을 넣는다.")
                    else:
                        check_purpose(rel(p), k, value, lang)

    # 5) Expo
    expo_app = False
    for p in files:
        if p.name == "app.json":
            try:
                expo = json.loads(read(p)).get("expo")
            except (json.JSONDecodeError, AttributeError):
                continue
            if not expo or "ios" not in expo:
                continue
            native = (p.parent / "ios").is_dir()
            expo_app = True
            info = expo["ios"].get("infoPlist", {})
            for k, v in info.items():
                if PURPOSE_KEY.match(k):
                    purposes[k] = rel(p)
                    check_purpose(rel(p), k, v)
            if native:
                continue
            apps += 1
            if "usesNonExemptEncryption" not in expo["ios"].get("config", {}) and "ITSAppUsesNonExemptEncryption" not in info:
                warn(rel(p), "암호화 사용 여부가 없음", "ios.config.usesNonExemptEncryption을 false로 넣는다 (HTTPS만 쓸 때).")
            if expo["ios"].get("supportsTablet"):
                warn(rel(p), "iPad 지원(supportsTablet)이 켜져 있음", "iPad 스크린샷과 iPad 심사가 필요하다. 아이폰 전용이면 false로 한다.")
            options = {}
            for plug in expo.get("plugins", []):
                name, opt = (plug[0], plug[1] if len(plug) > 1 else {}) if isinstance(plug, list) else (plug, {})
                options[name] = opt or {}
            pkg = p.parent / "package.json"
            deps = json.loads(read(pkg)).get("dependencies", {}) if pkg.exists() else {}
            for name, fields in EXPO_NEEDS.items():
                if name in deps or name in options:
                    for f in fields:
                        v = options.get(name, {}).get(f)
                        if v is False:
                            continue
                        if not isinstance(v, str) or purpose_problem("", v):
                            err(rel(p), f"{name}의 {f} 문구가 없거나 부족함", "plugins 설정에 앱 이름·용도·예시가 있는 문구를 넣는다. 안 쓰는 권한은 false로 한다.")

    if not apps:
        if yaml is None and generated:
            print("PyYAML이 없어 project.yml 구조는 자세히 보지 못함 (pip install pyyaml)")
        else:
            print("아이폰 앱 설정을 찾지 못함: 점검할 것이 없음")
            return

    # 6) 코드가 쓰는 권한에 문구가 있는지
    swift = {p: swift_code(p) for p in files if p.suffix == ".swift" and p.name != "Package.swift"}
    all_swift = "\n".join(swift.values())
    for pattern, keys in API_NEEDS:
        where = next((p for p, t in swift.items() if re.search(pattern, t)), None)
        if where and not any(k in purposes for k in keys):
            err(rel(where), f"코드는 권한을 쓰는데 {keys[0]}가 없음 (ITMS-90683, 쓰는 순간 앱이 꺼짐)", "Info.plist에 문구를 넣거나 그 코드를 지운다.")
    packages = {}
    for p in files:
        if p.name == "package.json":
            try:
                packages.update(json.loads(read(p)).get("dependencies", {}))
            except json.JSONDecodeError:
                pass
    for name, keys in PLUGIN_NEEDS.items():
        if name in packages and not any(k in purposes for k in keys):
            err("package.json", f"{name}를 쓰는데 {keys[0]}가 없음", "Info.plist에 문구를 넣는다.")
    if purposes and not any(k in purposes for k in {w for w, *_ in errors}):
        ok(f"권한 문구 {len(purposes)}종 확인")

    # 7) 개인정보 매니페스트
    manifests = [p for p in files if p.suffix == ".xcprivacy"]
    declared = set()
    for p in manifests:
        d = load_plist(p, rel(p))
        if d is not None:
            declared |= check_privacy_manifest(rel(p), d)
    if swift and not expo_app:
        for cat, pattern in REASON_APIS.items():
            where = next((p for p, t in swift.items() if re.search(pattern, t)), None)
            if where and cat not in declared:
                err(rel(where), f"{cat[len('NSPrivacyAccessedAPICategory'):]} API를 쓰는데 개인정보 매니페스트에 이유가 없음 (ITMS-91053)",
                    "PrivacyInfo.xcprivacy에 분류와 이유 코드를 넣는다.")
    if manifests:
        ok(f"개인정보 매니페스트 {len(manifests)}개 확인")

    check_icons(root, files)

    # 8) 결제·로그인·시험용 설정
    web = "\n".join(read(p) for p in files if p.suffix in (".ts", ".tsx", ".js", ".jsx") and p.stat().st_size < 400_000)
    code = all_swift + "\n" + web
    if re.search(r"\bimport StoreKit\b|native-purchases|expo-iap|react-native-iap|purchases-capacitor", code) \
            and re.search(r"\.purchase\(|purchaseProduct|requestPurchase|purchasePackage", code) \
            and not re.search(r"restorePurchase|AppStore\.sync|restoreTransactions|RestorePurchases", code, re.I):
        err("결제 코드", "구매 복원 버튼을 찾지 못함 (Apple 3.1.1)", "결제 화면에 '구매 복원'을 넣는다.")
    if re.search(r"GoogleSignIn|GIDSignIn|accounts\.google\.com/o/oauth2|FBSDKLogin", code) \
            and not re.search(r"SignInWithApple|ASAuthorizationAppleID|appleid\.apple\.com|expo-apple-authentication", code):
        warn("로그인 코드", "Google·Facebook 로그인은 있는데 Apple 로그인을 찾지 못함 (Apple 4.8)", "앱 안에서 다른 회사 로그인을 쓰면 Apple 로그인도 넣는다.")
    for p in files:
        if p.suffix in (".ts", ".tsx", ".swift", ".js") and re.search(r"\b(BETA|TESTER)_\w*(PREMIUM|UNLOCK)\w*\s*(:\s*\w+\s*)?=\s*true\b", read(p)):
            err(rel(p), "시험용 '모두 무료' 설정이 켜져 있음", "심사용 빌드에서는 false로 한다. 심사관에게 결제 화면이 안 보이면 거절된다 (칼로냠 PR #91).")

    button = re.compile(r"""["'>](Allow (?:the )?(?:camera|photos?|microphone|location|notifications?|contacts|tracking)(?: access)?|(?:카메라|사진|마이크|위치|알림|연락처) (?:접근 )?허용(?:하기)?)["'<]""", re.I)
    seen = set()  # 같은 글자는 한 번만 알린다
    for p in files:
        if p.suffix in (".ts", ".tsx", ".js", ".jsx", ".swift", ".json", ".xcstrings") and p.stat().st_size < 2_000_000 and (m := button.search(read(p))) and m.group(1) not in seen:
            seen.add(m.group(1))
            warn(rel(p), f'권한 안내 버튼으로 보이는 글자: "{m.group(1)}" (Apple 5.1.1(iv))', "권한 창 앞에 띄우는 안내의 버튼이면 'Continue'나 'Next'로 바꾼다. 다른 용도면 그대로 둔다.")

    # 9) 클라우드 빌드 설정
    for p in files:
        if p.name in ("codemagic.yaml", "codemagic.yml"):
            check_codemagic(rel(p), read(p), load_yaml(p, rel(p)))
        elif p.name == "eas.json":
            try:
                submit = json.loads(read(p)).get("submit", {})
            except json.JSONDecodeError as e:
                err(rel(p), f"파일 형식이 깨짐: {e}", "JSON을 고친다.")
                continue
            for name, s in submit.items():
                key = (s.get("ios") or {}).get("ascApiKeyPath", "")
                # EAS 서버에서는 건너뛴다: 제출 스크립트가 그 실행에만 쓰는 임시 키 경로를 넣어 둔 것일 수 있다
                if not os.environ.get("EAS_BUILD") and (key.startswith(("/tmp", "/var/folders")) or "scratchpad" in key):
                    err(rel(p), f"submit.{name}의 ascApiKeyPath가 임시 폴더를 가리킴", "다음 제출 때 키를 못 찾아 실패한다. ascApiKeyPath·ascApiKeyId·ascApiKeyIssuerId 세 줄을 모두 지워 EAS에 저장된 키를 쓴다 (일부만 남기면 오류).")


def check_codemagic(where, text, conf):
    if conf is None:
        return
    for name, w in (conf.get("workflows") or {}).items():
        at = f"{where} ({name})"
        publishes = "app_store_connect" in (w.get("publishing") or {})
        signing = (w.get("environment") or {}).get("ios_signing") or {}
        scripts = "\n".join(str(s.get("script", "")) if isinstance(s, dict) else str(s) for s in w.get("scripts") or [])
        if signing.get("certificates") and not signing.get("provisioning_profiles") and not signing.get("distribution_type"):
            err(at, "ios_signing에 인증서만 있고 프로필이 없음", "distribution_type + bundle_identifier를 쓰거나 provisioning_profiles도 적는다 (StudyDial PR #6).")
        if (w.get("triggering") or {}).get("events"):
            warn(at, "코드를 올릴 때마다 빌드가 자동으로 돈다", "무료 빌드 시간이 줄어든다. events를 비우고 필요할 때만 시작한다.")
        if not publishes:
            continue
        if not re.search(r"agvtool|CFBundleVersion|CURRENT_PROJECT_VERSION", scripts):
            err(at, "빌드 번호를 올리는 단계가 없음 (ITMS-90189)", "같은 번호는 두 번 올릴 수 없다. agvtool new-version -all로 매번 올린다.")
        first = scripts.find("ios_preflight.py")
        if first < 0:
            warn(at, "제출 전 자동 점검 단계가 없음", "맨 앞에 소스 점검, IPA를 만든 뒤에 --ipa 점검을 넣는다.")
        elif "--ipa" not in scripts:
            warn(at, "완성된 앱(--ipa) 점검 단계가 없음", "IPA를 만든 뒤에 넣는다.")


# ---------- 완성된 앱(IPA) 점검 ----------
def check_ipa(path):
    z = zipfile.ZipFile(path)
    names = z.namelist()
    bundles = sorted({m.group(1) for n in names if (m := re.match(r"(Payload/(?:.+/)?[^/]+\.(?:app|appex))/Info\.plist$", n))}, key=len)
    if not bundles:
        err(path, "앱이 들어 있지 않음", "IPA 파일이 맞는지 확인한다.")
        return
    main = plistlib.loads(z.read(f"{bundles[0]}/Info.plist"))
    versions = (main.get("CFBundleShortVersionString"), main.get("CFBundleVersion"))
    print(f"앱: {main.get('CFBundleIdentifier')} {versions[0]} ({versions[1]}), {main.get('DTSDKName', 'SDK 모름')}")

    sdk = re.search(r"(\d+)", str(main.get("DTPlatformVersion", "")))
    if sdk and int(sdk.group(1)) < MIN_SDK:
        err(bundles[0], f"iOS {main['DTPlatformVersion']} SDK로 만듦", f"Xcode {MIN_SDK} 이상으로 빌드한다. App Store Connect가 업로드를 받지 않는다.")
    check_app_plist(bundles[0], main)
    if 2 in main.get("UIDeviceFamily", []):
        check_ipad(bundles[0], main)

    count = 0
    for b in bundles:
        info = plistlib.loads(z.read(f"{b}/Info.plist"))
        if (info.get("CFBundleShortVersionString"), info.get("CFBundleVersion")) != versions:
            err(b, f"버전이 앱과 다름: {info.get('CFBundleShortVersionString')} ({info.get('CFBundleVersion')}) (ITMS-90473)", "위젯·시계 앱의 버전과 빌드 번호를 앱과 같게 한다.")
        keys = {k: v for k, v in info.items() if PURPOSE_KEY.match(k)}
        for k, v in info.items():
            if isinstance(v, str) and re.search(r"\$\(\w+\)", v):
                err(b, f"{k}에 바뀌지 않은 값이 남아 있음: {v}", "빌드 설정에 그 값을 정한다.")
        for k, v in keys.items():
            check_purpose(f"{b}/Info.plist", k, v)
        for n in names:
            m = re.match(re.escape(b) + r"/([^/]+)\.lproj/InfoPlist\.strings$", n)
            if m:
                for k, v in parse_strings(z.read(n)).items():
                    if PURPOSE_KEY.match(k):
                        count += 1
                        check_purpose(n, k, v, m.group(1))
        count += len(keys)
    if not any("권한 문구" in e[1] for e in errors):
        ok(f"권한 문구 {count}개 (모든 언어) 확인")

    privacy = f"{bundles[0]}/PrivacyInfo.xcprivacy"
    if privacy in names:
        check_privacy_manifest(privacy, plistlib.loads(z.read(privacy)))
        ok("개인정보 매니페스트 들어 있음")
    else:
        warn(bundles[0], "앱에 PrivacyInfo.xcprivacy가 없음", "UserDefaults 등을 쓰면 ITMS-91053이 온다. 매니페스트를 앱 타깃에 넣는다.")

    cap = f"{bundles[0]}/capacitor.config.json"
    if cap in names and not json.loads(z.read(cap)).get("packageClassList"):
        err(cap, "Capacitor 플러그인 목록(packageClassList)이 비어 있음", "npx cap sync ios를 돌린 결과를 쓴다. 비어 있으면 플러그인이 등록되지 않아 화면이 멈춘다 (OnePouch 빌드 8).")
    if cap in names and f"{bundles[0]}/public/index.html" not in names:
        err(bundles[0], "앱 안에 웹 화면(public/index.html)이 없음", "npx cap sync ios 전에 웹을 빌드한다.")


def main():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="아이폰 앱 제출 전 자동 점검")
    ap.add_argument("folder", nargs="?", default=".", help="프로젝트 폴더")
    ap.add_argument("--ipa", nargs="+", help="완성된 IPA 파일")
    a = ap.parse_args()
    if a.ipa:
        for f in a.ipa:
            check_ipa(Path(f))
    else:
        check_source(Path(a.folder).resolve())

    for title, mark, items in (("오류: 고치기 전에는 올리지 않는다", "✗", errors), ("주의: 한 번 확인", "⚠", warnings)):
        items = list(dict.fromkeys(items))
        if items:
            print(f"\n{title} ({len(items)})")
            for where, what, fix in items:
                print(f"  {mark} {what}\n      위치: {where}\n      할 일: {fix}")
    if passed:
        print("\n통과: " + ", ".join(dict.fromkeys(passed)))
    print(f"\n결과: 오류 {len(set(errors))}, 주의 {len(set(warnings))}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
