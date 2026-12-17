import os
import time
from flask import Flask, request, jsonify
import requests
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

AES_KEY = b'4>!?DMF*4U+:T$.4'
AES_IV = b'tru1*eN!tIC.b}j~'
BOOTSTRAP_VERSION = "1.135.2"
BOOTSTRAP_RELEASE = "OB56"
FALLBACK_VERSION_CODE = "2019121503"
PLATFORM_FIELD = 70

FIELD_94 = "KqsHTwiTohVhL9t8dpkxEb+jnDYS4XLx3F617IpTZGMdiHOry35g2vDq4qeKEYV2tvoXWzkaKK46MPd0Zxrs7OgDN9vPvi4c64TQffvaCBIFBMOH"
FIELD_102 = bytes.fromhex("4001164e020d0b5364")
FIELD_108 = bytes.fromhex("47475245010101006b020000966fe669f7b53b3a128690a879e4888138ef11480103b4902e4200ad68fba25ce117cc06f1715112325b0f0c53657c1ad2a7e37e35a95df28b709e091343dbb55e132ce3f387c2d9e5becfe6cbdfc8a4c30450fbca3b80c87b53e999dd3534be12ac811ee8c043a262f2c64c7a461cea083d9415d392eeeddeeeeac4735834db3459d2551f771d4752d8dc1b28cef9b9702b4191ec3619091dfb1b54ac47af3915d7afeaf9f45e33a878e846502f5aaefd2ba5faa44958df675130fa55902901f009cc4dc0fe067ddf88b71c5490ff5d0243c7ffdf3dd224f1902ca718bbd36d32c082e6127ebe9f054cad8a372fdc50d6dd464ba3e441f2628a3a7507428c2a32626699e1ba790958e0720ac708cc9e00b1c52ded33c87cf8909eec19a07c8623b826a575d5e19381f794d7a15c103ffc26be796eadf06734a9adb819a6d9204785fa4fd0dc71750a623e17adcf737aaff94f5622874c617520df8fde6ccc74403a5b75b492bbad087615a1e51ba34807227a74f39ebe6adf526d92dee15af15dc11953b6ee66ef8d37a9850a3e1dbdca9992ace8d7695af15c178702627436e25b9433dbee11d4cdd33e3edf54c41eca69a27164289238239797fc1434dc6f74ea31af405276b06027e3b5579208553881d7c24afc118ce32d487c9c7daf1a0b00088d96cffb558e6b6833e1f9c2045f036d99ca8343db484d00beb5bf0ad49f9a4943df914d56c55783455470a6d062c98ce8fe18104d2c93ac15d51a436102f3a08358bdcd9ec9efad6fd9ee894249d6645d920a33da8f601587c713b259e534ae9d58440a7db42ac0a45997dd81273a5559a4288aade781a4fca201d569603949b6c633e6ee6b09b0b3895ca76a705695f299e6a41757897c55cf4b5f84c3eed8a0d6dc3e9aea426ec1c75a5c7a916ab6")


def _wv(v):
    o = bytearray()
    while v > 127:
        o.append((v & 0x7F) | 0x80)
        v >>= 7
    o.append(v)
    return bytes(o)


def _fv(f, v):
    return _wv((f << 3) | 0) + _wv(v)


def _fs(f, s):
    b = s.encode("utf-8")
    return _wv((f << 3) | 2) + _wv(len(b)) + b


def _fb(f, b):
    return _wv((f << 3) | 2) + _wv(len(b)) + b


def _build(fields):
    out = bytearray()
    for fn, val in fields.items():
        if isinstance(val, bool):
            out += _fv(fn, 1 if val else 0)
        elif isinstance(val, int):
            out += _fv(fn, val)
        elif isinstance(val, str):
            out += _fs(fn, val)
        elif isinstance(val, bytes):
            out += _fb(fn, val)
    return bytes(out)


def _rv(data, off):
    r, s = 0, 0
    while True:
        b = data[off]
        off += 1
        r |= (b & 0x7F) << s
        if not (b & 0x80):
            break
        s += 7
    return r, off


def _parse(data):
    out, off = {}, 0
    while off < len(data):
        try:
            t, off = _rv(data, off)
        except Exception:
            break
        fn, wt = t >> 3, t & 7
        try:
            if wt == 0:
                out[fn], off = _rv(data, off)
            elif wt == 2:
                ln, off = _rv(data, off)
                raw = data[off:off + ln]
                off += ln
                try:
                    out[fn] = raw.decode("utf-8")
                except Exception:
                    out[fn] = raw.hex()
            else:
                break
        except Exception:
            break
    return out


def _enc(plain):
    return AES.new(AES_KEY, AES.MODE_CBC, AES_IV).encrypt(pad(plain, AES.block_size))


def _version_info():
    url = ("https://version.ggwhitehawk.com/live/ver.php"
           f"?version={BOOTSTRAP_VERSION}&lang=en&device=android&channel=3rd_party"
           "&appstore=thirdparty&region=DEFAULT"
           f"&release_version={BOOTSTRAP_RELEASE}"
           "&whitelist_version=1.8.1&whitelist_sp_version=1.0.0"
           "&device_name=vivo%20V2238"
           "&device_CPU=ARM64%20FP%20ASIMD%20AES"
           "&device_GPU=Mali-G610"
           "&device_mem=5460")
    h = {
        "Host": "version.ggwhitehawk.com",
        "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "X-GA-SV": str(int(time.time())),
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
    }
    r = requests.get(url, headers=h, timeout=30, verify=False)
    r.raise_for_status()
    return r.json()


def _build_payload(access_token, open_id, cv, rv, cvc, platform):
    return _build({
        3: time.strftime("%Y-%m-%d %H:%M:%S"),
        4: "free fire",
        5: 1,
        7: cv,
        8: "Android OS 13 / API-33 (TP1A.220624.014_MOD1/eng.compil.20241021.172233)",
        9: "Handheld",
        10: "45412",
        11: "WIFI",
        12: 1280,
        13: 720,
        14: "360",
        15: "ARM64 FP ASIMD AES | 2256 | 8",
        16: 5459,
        17: "Mali-G610",
        18: "OpenGL ES 3.2 v1.g18p0-01eac0.cd571ae59e7ea544df5464df2f921592",
        19: "Google|dcb19845-ccc2-461c-b25d-3649968b6e56",
        20: "162.128.225.202",
        21: "en",
        22: open_id,
        23: "4",
        24: "Handheld",
        25: "vivo V2238",
        26: "SG",
        29: access_token,
        30: 1,
        41: "45412",
        42: "WIFI",
        57: "1ac4b80ecf0478a44203bf8fac6120f5",
        60: 28294,
        61: 23330,
        62: 2268,
        64: 23458,
        65: 28294,
        66: 23458,
        67: 28294,
        PLATFORM_FIELD: platform,
        73: 1,
        74: "/data/app/~~WdrRGrSpLpM8bAOBWGlNbA==/com.dts.freefireth-6xEWJNa-_NAixi-6sdVZ4Q==/lib/arm64",
        76: 1,
        77: "5c88d87289ac28a96ef28de08b51e00c|/data/app/~~WdrRGrSpLpM8bAOBWGlNbA==/com.dts.freefireth-6xEWJNa-_NAixi-6sdVZ4Q==/base.apk",
        78: 6,
        79: 2,
        81: "64",
        83: cvc,
        85: 3,
        86: "OpenGLES2",
        87: 8191,
        88: 4,
        92: 10247,
        93: "3rd_party",
        94: FIELD_94,
        95: 2000000,
        96: '{"cur_rate":[30,45,60],"support_etc2":false}',
        97: 1,
        98: 1,
        99: "4",
        100: "4",
        102: FIELD_102,
        104: 54817,
        105: 1,
        106: "https://dl.cdn.freefiremobile.com/live/ABHotUpdates/|https://dl-core.cdn.freefiremobile.com/live/ABHotUpdates/|6a424c8e961f5b2ca2bb70259b5a2685",
        107: "1.4ef81b4991eb0446",
        108: FIELD_108,
    })


def _post_major(url, access_token, open_id, cv, rv, cvc, platform):
    plain = _build_payload(access_token, open_id, cv, rv, cvc, platform)
    enc = _enc(plain)
    host = url.split("://", 1)[1].split("/", 1)[0]
    h = {
        "Host": host,
        "User-Agent": "UnityPlayer/2018.4.12f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "Accept": "*/*",
        "Accept-Encoding": "deflate, gzip",
        "X-GA-SV": str(int(time.time())),
        "Authorization": "Bearer",
        "X-GA": "v1 1",
        "ReleaseVersion": rv,
        "Content-Type": "application/x-www-form-urlencoded",
        "X-Unity-Version": "2018.4.12f1",
        "Content-Length": str(len(enc)),
    }
    return requests.post(url, data=enc, headers=h, timeout=30, verify=False)


def _parse_resp(content):
    for off in (64, 0, 8, 16, 32, 48, 56, 72, 80, 96, 112, 128):
        if off >= len(content):
            continue
        try:
            p = _parse(content[off:])
        except Exception:
            continue
        v = p.get(8)
        if isinstance(v, str) and v.startswith("eyJ"):
            return p
    return _parse(content[64:] if len(content) > 64 else content)


def _grant(uid, password):
    return requests.post(
        "https://100067.connect.garena.com/api/v2/oauth/guest/token:grant",
        headers={"Content-Type": "application/json", "User-Agent": "GarenaMSDK/4.0.19"},
        json={
            "client_id": 100067,
            "client_secret": "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3",
            "client_type": 2,
            "password": password,
            "response_type": "token",
            "uid": int(uid),
        },
        timeout=20,
    )


def _inspect(token):
    return requests.get(
        "https://100067.connect.garena.com/oauth/token/inspect",
        params={"token": token},
        timeout=20,
    )


app = Flask(__name__)


@app.route("/token", methods=["GET"])
def login():
    uid = request.args.get("uid")
    password = request.args.get("password")
    access_token = request.args.get("access_token")

    preferred_platform = 4
    source = None

    if access_token:
        source = "inspect"
        try:
            r = _inspect(access_token)
        except Exception as e:
            return jsonify({"success": False, "error": "inspect exception", "detail": str(e)}), 502
        if r.status_code != 200:
            return jsonify({"success": False, "error": "inspect failed", "status": r.status_code, "detail": r.text}), 400
        try:
            j = r.json()
        except Exception:
            return jsonify({"success": False, "error": "inspect non-json", "raw": r.text}), 500
        d = j.get("data", j)
        open_id = d.get("open_id")
        uid = d.get("uid", uid)
        preferred_platform = d.get("main_active_platform") or d.get("platform") or 4
        if not open_id:
            return jsonify({"success": False, "error": "no open_id in inspect", "detail": j}), 400
    elif uid and password:
        source = "grant"
        try:
            r = _grant(uid, password)
        except Exception as e:
            return jsonify({"success": False, "error": "grant exception", "detail": str(e)}), 502
        if r.status_code != 200:
            return jsonify({"success": False, "error": "grant failed", "status": r.status_code, "detail": r.text}), 400
        try:
            j = r.json()
        except Exception:
            return jsonify({"success": False, "error": "grant non-json", "raw": r.text}), 500
        if j.get("code") != 0:
            return jsonify({"success": False, "error": "grant error", "detail": j}), 400
        d = j.get("data", {})
        access_token = d.get("access_token")
        open_id = d.get("open_id")
        uid = d.get("uid", uid)
        preferred_platform = d.get("main_active_platform") or d.get("platform") or 4
        if not access_token or not open_id:
            return jsonify({"success": False, "error": "missing token/open_id", "detail": j}), 400
    else:
        return jsonify({"success": False, "error": "provide access_token or uid+password"}), 400

    try:
        info = _version_info()
    except Exception as e:
        return jsonify({"success": False, "error": "version fetch failed", "detail": str(e)}), 500

    cv = str(info.get("remote_version") or BOOTSTRAP_VERSION)
    rv = str(info.get("latest_release_version") or BOOTSTRAP_RELEASE)
    cvc = str(info.get("client_version_code") or info.get("version_code") or FALLBACK_VERSION_CODE)
    server_url = (info.get("server_url") or "").rstrip("/")
    if not server_url:
        return jsonify({"success": False, "error": "no server_url", "detail": info}), 500
    major_url = server_url + "/MajorLogin"

    try:
        preferred_platform = int(preferred_platform)
    except Exception:
        preferred_platform = 4
    if preferred_platform < 1 or preferred_platform > 9:
        preferred_platform = 4

    order = [preferred_platform] + [p for p in range(1, 10) if p != preferred_platform]

    tried = []
    for platform in order:
        try:
            r = _post_major(major_url, access_token, open_id, cv, rv, cvc, platform)
        except Exception as e:
            tried.append({"platform": platform, "status": 0, "error": str(e)})
            continue
        tried.append({"platform": platform, "status": r.status_code, "bytes": len(r.content)})
        if r.status_code != 200:
            continue
        try:
            parsed = _parse_resp(r.content)
        except Exception:
            continue
        jwt_val = parsed.get(8)
        if isinstance(jwt_val, str) and jwt_val.startswith("eyJ"):
            return jsonify({
                "success": True,
                "access_token": access_token,
                "open_id": open_id,
                "platform_id": platform,
                "token": jwt_val,
            }), 200

    return jsonify({
        "success": False,
        "error": "no platform returned 200 with valid JWT",
        "source": source,
        "preferred_platform": preferred_platform,
        "tried": tried,
    }), 502


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
