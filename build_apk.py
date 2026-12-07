import os
import re
import sys
import shutil
import subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)

# 1. Detect Android SDK
sdk_candidates = [
    os.environ.get("ANDROID_HOME", ""),
    os.environ.get("ANDROID_SDK_ROOT", ""),
    "/usr/local/lib/android/sdk",
    os.path.expanduser("~/Android/Sdk"),
]
sdk_dir = next((p for p in sdk_candidates if p and os.path.isdir(p)), "")
if not sdk_dir:
    print("ERROR: Android SDK not found on runner!")
    sys.exit(1)

print("Detected ANDROID_SDK:", sdk_dir)

# 2. Write local.properties
with open(os.path.join(ROOT, "local.properties"), "w", encoding="utf-8") as f:
    f.write("sdk.dir=" + sdk_dir.replace("\\", "/") + "\n")

# 3. Ensure all Android SDK licenses are accepted
lic_dir = os.path.join(sdk_dir, "licenses")
lic_content = (
    "8933bad161af4178b1185d1a37fbf41ea5269c55\n"
    "d56f5187479451eabf01fb78af6dfcb131a6481e\n"
    "24333f8a63b6825ea9c5514f83c2829b004d1fee\n"
)
prev_lic = "84831b9409646a918e30573bab4c9c91346d8abd\n"
try:
    os.makedirs(lic_dir, exist_ok=True)
    with open(os.path.join(lic_dir, "android-sdk-license"), "w") as f:
        f.write(lic_content)
    with open(os.path.join(lic_dir, "android-sdk-preview-license"), "w") as f:
        f.write(prev_lic)
except PermissionError:
    subprocess.run(["sudo", "mkdir", "-p", lic_dir], check=False)
    subprocess.run(["sudo", "tee", os.path.join(lic_dir, "android-sdk-license")], input=lic_content.encode(), stdout=subprocess.DEVNULL, check=False)
    subprocess.run(["sudo", "tee", os.path.join(lic_dir, "android-sdk-preview-license")], input=prev_lic.encode(), stdout=subprocess.DEVNULL, check=False)

# 4. Auto-match compileSdk to an ALREADY INSTALLED platform (prefer 34, then 35, then highest >= 33)
plat_dir = os.path.join(sdk_dir, "platforms")
installed_apis = []
if os.path.isdir(plat_dir):
    for entry in os.listdir(plat_dir):
        m = re.match(r"^android-(\d+)$", entry)
        if m:
            installed_apis.append(int(m.group(1)))
installed_apis.sort()
print("Installed Android SDK platforms:", installed_apis)

chosen_api = 34
if 34 in installed_apis:
    chosen_api = 34
elif 35 in installed_apis:
    chosen_api = 35
elif installed_apis:
    high = [x for x in installed_apis if x >= 33]
    if high:
        chosen_api = high[-1]

print("Using compileSdk =", chosen_api)
app_gradle = os.path.join(ROOT, "app", "build.gradle.kts")
txt = open(app_gradle, "r", encoding="utf-8").read()
txt = re.sub(r"compileSdk\s*=\s*\d+", f"compileSdk = {chosen_api}", txt)
open(app_gradle, "w", encoding="utf-8").write(txt)

# 5. Run Gradle assembleDebug
print("Running gradle assembleDebug...")
proc = subprocess.run(
    ["gradle", "assembleDebug", "--no-daemon", "--console=plain"],
    cwd=ROOT,
    capture_output=True,
    text=True
)
if proc.returncode != 0:
    print("========== BUILD ERROR OUTPUT ==========")
    combined = (proc.stdout or "") + "\n" + (proc.stderr or "")
    lines = [l for l in combined.splitlines() if "Deprecated Gradle features" not in l and "warning-mode" not in l]
    for l in lines[-45:]:
        print(l)
    sys.exit(proc.returncode)

apk_src = os.path.join(ROOT, "app", "build", "outputs", "apk", "debug", "app-debug.apk")
apk_dst = os.path.join(ROOT, "XAUUSD_AI_v7.apk")
shutil.copyfile(apk_src, apk_dst)
print("SUCCESS! APK READY:", apk_dst, os.path.getsize(apk_dst), "bytes")
