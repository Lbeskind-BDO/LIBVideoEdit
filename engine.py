"""FFmpeg 명령 생성/실행 (UI와 분리)"""
import os, re, shutil, subprocess, sys, tempfile

NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def find_ffmpeg():
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    for d in (base, os.path.dirname(sys.executable)):
        p = os.path.join(d, "ffmpeg.exe")
        if os.path.isfile(p):
            return p
    p = shutil.which("ffmpeg")
    if p:
        return p
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def probe(path):
    r = subprocess.run([find_ffmpeg(), "-hide_banner", "-i", path], capture_output=True,
                       encoding="utf-8", errors="replace", creationflags=NOWIN)
    s = r.stderr
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", s)
    v = re.search(r"Stream #.*?Video:.*?\b(\d{2,5})x(\d{2,5})\b.*", s)
    if not d or not v:
        raise ValueError("영상을 읽을 수 없습니다: " + os.path.basename(path))
    w, h = int(v[1]), int(v[2])
    rot = re.search(r"rotation of (-?[\d.]+)", s)
    if rot and round(abs(float(rot[1]))) % 180 == 90:
        w, h = h, w
    f = re.search(r"([\d.]+) fps", v[0])
    fps = float(f[1]) if f else 30.0
    c = re.search(r"Video: (\w+)", s)
    return dict(codec=c[1].lower() if c else "", dur=int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3]), w=w, h=h,
                fps=min(fps, 120.0) or 30.0, audio=len(re.findall(r"Stream #.*?Audio:", s)))


def pieces(keep, speeds):
    """남길 구간을 배속 경계에서 잘라 [(시작, 끝, 배속)] 반환"""
    out = []
    for a, b in keep:
        cuts = sorted({a, b, *[t for s, e, _ in speeds for t in (s, e) if a < t < b]})
        for x, y in zip(cuts, cuts[1:]):
            if y - x < 0.05:
                continue
            sp, mid = 1.0, (x + y) / 2
            for s, e, v in speeds:
                if s <= mid < e:
                    sp = v
            out.append((x, y, sp))
    return out


def _atempo(sp):
    f = []
    while sp > 2:
        f.append("atempo=2.0"); sp /= 2
    while sp < 0.5:
        f.append("atempo=0.5"); sp /= 0.5
    if abs(sp - 1) > 1e-3:
        f.append(f"atempo={sp:.4f}")
    return f


def _audio_post(volume, auto):
    f = []
    if auto:
        f += ["loudnorm=I=-14:TP=-1.5:LRA=11", "aresample=48000"]
    if volume != 100:
        f.append(f"volume={volume / 100:.2f}")
    return ",".join(f) or "anull"


def _scale(height, src_h):
    return f"scale=-2:{height}:flags=lanczos," if height and height < src_h else "scale=trunc(iw/2)*2:trunc(ih/2)*2,"


# 임시 파일(구간별 중간본) 형식: 화질 손실이 거의 없고 빠름
PART = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "14"]
PCM = ["-c:a", "pcm_s16le", "-ar", "48000", "-ac", "2"]


def _audio_part(tracks, dur, sp=1.0):
    """tracks개의 오디오를 섞어 정확히 dur초로. 없으면 무음"""
    if not tracks:
        return f"anullsrc=r=48000:cl=stereo,atrim=duration={dur:.3f}[a]"
    g, labels = [], ""
    for t in range(tracks):
        g.append(f"[0:a:{t}]asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo[t{t}]")
        labels += f"[t{t}]"
    f = ([f"amix=inputs={tracks}:normalize=0"] if tracks > 1 else []) + _atempo(sp)
    f += [f"apad=whole_dur={dur:.3f}", f"atrim=duration={dur:.3f}"]
    g.append(labels + ",".join(f) + "[a]")
    return ";".join(g)


def fx_chain(fx, w, h):
    """효과(회전/뒤집기/크롭/색보정) 필터 문자열과 결과 크기"""
    f = []
    c = fx.get("crop")
    if c:
        cw, ch = max(16, int(c[2] * w) // 2 * 2), max(16, int(c[3] * h) // 2 * 2)
        cx, cy = min(max(0, int(c[0] * w) // 2 * 2), w - cw), min(max(0, int(c[1] * h) // 2 * 2), h - ch)
        f.append(f"crop={cw}:{ch}:{cx}:{cy}"); w, h = cw, ch
    r = fx.get("rot", 0)
    if r == 90: f.append("transpose=1"); w, h = h, w
    elif r == 270: f.append("transpose=2"); w, h = h, w
    elif r == 180: f += ["hflip", "vflip"]
    if fx.get("hflip"): f.append("hflip")
    if fx.get("vflip"): f.append("vflip")
    if fx.get("aspect"):
        a, b = map(int, fx["aspect"].split(":"))
        if w * b > h * a:
            cw, ch = int(h * a / b) // 2 * 2, h // 2 * 2
        else:
            cw, ch = w // 2 * 2, int(w * b / a) // 2 * 2
        f.append(f"crop={cw}:{ch}"); w, h = cw, ch
    br, ct, sa = fx.get("bright", 0), fx.get("contrast", 0), fx.get("sat", 100)
    if br or ct or sa != 100:
        f.append(f"eq=brightness={br / 100 * 0.3:.3f}:contrast={1 + ct / 100:.2f}:saturation={sa / 100:.2f}")
    return ",".join(f), w, h


def edit_graph(src, info, keep, speeds, blurs, subs, height, volume, auto, fx=None):
    """blurs: [(x,y,w,h,시작,끝)] 원본 픽셀 / subs: [(png,x,y,시작,끝)]"""
    fx = fx or {}
    ps = pieces(keep, speeds)
    if not ps:
        raise ValueError("남은 구간이 없습니다.")
    sigma = max(8, info["h"] * 0.0125)
    has_a = info["audio"] > 0
    parts, total = [], 0.0
    for a, b, sp in ps:
        dur = (b - a) / sp
        total += dur
        inputs = ["-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", src]
        graph, cur, step, n = ["[0:v]setpts=PTS-STARTPTS,format=yuv420p[s0]"], "s0", 0, 1
        for x, y, w, h, s, e, mode, lv in blurs:
            if e <= a or s >= b:
                continue
            step += 1
            nxt = f"s{step}"
            if mode == "mosaic":
                k = max(6, int(info["h"] // 45 * (0.6, 1, 1.8)[lv - 1]))
                fx = f"scale=w='max(2,trunc(iw/{k}))':h='max(2,trunc(ih/{k}))':flags=bilinear,scale={w}:{h}:flags=neighbor"
            else:
                fx = f"gblur=sigma={sigma * (0.5, 1, 2)[lv - 1]:.1f}:steps=3"
            graph.append(f"[{cur}]split[{nxt}m][{nxt}c];[{nxt}c]crop={w}:{h}:{x}:{y},{fx}[{nxt}b];"
                         f"[{nxt}m][{nxt}b]overlay={x}:{y}:enable='between(t,{max(0, s - a):.3f},{e - a:.3f})'[{nxt}]")
            cur = nxt
        for png, x, y, s, e in subs:
            if e <= a or s >= b:
                continue
            step += 1
            nxt = f"s{step}"
            inputs += ["-i", png]
            graph.append(f"[{cur}][{n}:v]overlay={x}:{y}:enable='between(t,{max(0, s - a):.3f},{e - a:.3f})'[{nxt}]")
            cur, n = nxt, n + 1
        chain, fw, fh = fx_chain(fx, info["w"], info["h"])
        if chain:
            step += 1
            graph.append(f"[{cur}]{chain}[s{step}]")
            cur = f"s{step}"
        if fx.get("wm") and os.path.isfile(fx["wm"]):
            step += 1
            inputs += ["-i", fx["wm"]]
            pos = ("20:20", "W-w-20:20", "20:H-h-20", "W-w-20:H-h-20")[fx.get("wm_pos", 3)]
            graph.append(f"[{n}:v]scale={max(16, int(fw * 0.15)) // 2 * 2}:-1,format=rgba,colorchannelmixer=aa=0.85[w{n}];"
                         f"[{cur}][w{n}]overlay={pos}[s{step}]")
            cur, n = f"s{step}", n + 1
        graph.append(f"[{cur}]setpts=PTS/{sp},fps={info['fps']:.3f},{_scale(height, fh)}format=yuv420p,setsar=1[v]")
        maps = ["-map", "[v]"]
        if has_a:
            graph.append(_audio_part(info["audio"], dur, sp))
            maps += ["-map", "[a]", *PCM]
        parts.append(([*inputs, "-filter_complex", ";".join(graph), *maps, *PART, "-t", f"{dur:.3f}"], dur))
    return parts, has_a, total, _audio_post(volume, auto), info["fps"]


def join_graph(files, height):
    """여러 영상 이어 붙이기 (첫 영상의 해상도/프레임 기준)"""
    infos = [probe(f) for f in files]
    W, H, fps = infos[0]["w"] // 2 * 2, infos[0]["h"] // 2 * 2, infos[0]["fps"]
    has_a = any(i["audio"] for i in infos)
    parts = []
    for f, i in zip(files, infos):
        graph = [f"[0:v]setpts=PTS-STARTPTS,scale={W}:{H}:force_original_aspect_ratio=decrease,"
                 f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,fps={fps:.3f},{_scale(height, H)}format=yuv420p,setsar=1[v]"]
        maps = ["-map", "[v]"]
        if has_a:
            graph.append(_audio_part(i["audio"], i["dur"]))
            maps += ["-map", "[a]", *PCM]
        parts.append((["-i", f, "-filter_complex", ";".join(graph), *maps, *PART, "-t", f"{i['dur']:.3f}"], i["dur"]))
    return parts, has_a, sum(i["dur"] for i in infos), "anull", fps


class Cancelled(Exception):
    pass


def _run(args, total, on_progress, job):
    with tempfile.TemporaryFile() as err:
        p = subprocess.Popen([find_ffmpeg(), "-hide_banner", "-v", "error", "-y", "-progress", "pipe:1", "-nostats", *args],
                             stdout=subprocess.PIPE, stderr=err, stdin=subprocess.DEVNULL, creationflags=NOWIN)
        job["proc"] = p
        for line in p.stdout:
            if line.startswith(b"out_time_us="):
                try:
                    on_progress(min(1.0, max(0.0, int(line[12:]) / 1e6 / total)))
                except ValueError:
                    pass
        p.wait()
        if job.get("cancel"):
            raise Cancelled()
        if p.returncode:
            err.seek(0)
            raise RuntimeError(err.read().decode("utf-8", "replace")[-800:])


def encode(plan, out, target_mb, gpu, on_progress, job, fx=None):
    """1) 구간별 중간본 생성 2) 합쳐서 최종 인코딩"""
    parts, has_a, total, post, fps = plan
    with tempfile.TemporaryDirectory(prefix="libve_") as td:
        done = 0.0
        for n, (args, dur) in enumerate(parts):
            _run([*args, os.path.join(td, f"p{n}.mkv")], dur,
                 lambda x: on_progress((done + x * dur) / total * 0.4), job)
            done += dur
        lst = os.path.join(td, "list.txt")
        with open(lst, "w", encoding="utf-8") as f:
            f.writelines(f"file 'p{n}.mkv'\n" for n in range(len(parts)))
        fx = fx or {}
        ext = os.path.splitext(out)[1].lower()
        cat = ["-f", "concat", "-safe", "0", "-i", lst]
        has_a = has_a and not fx.get("mute")
        fd = min(float(fx.get("fade", 0) or 0), total / 2)
        if has_a and fd > 0:
            post += f",afade=t=in:st=0:d={fd:.2f},afade=t=out:st={max(0, total - fd):.2f}:d={fd:.2f}"
        if ext == ".mp3":
            if not has_a:
                raise ValueError("소리가 없는 영상이라 mp3로 저장할 수 없습니다.")
            _run([*cat, "-map", "0:a", "-af", post, "-vn", "-c:a", "libmp3lame", "-b:a", "192k", out], total,
                 lambda x: on_progress(0.4 + x * 0.6), job)
            return
        if ext == ".gif":
            gw, gf = int(fx.get("gif_w", 480)), int(fx.get("gif_fps", 12))
            sc = f"scale='min({gw},iw)':-2:flags=lanczos" if gw else "scale=iw:-2:flags=lanczos"
            g = (f"[0:v]fps={gf},{sc},split[a][b];"
                 "[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4[o]")
            _run([*cat, "-filter_complex", g, "-map", "[o]", "-loop", "0", out], total,
                 lambda x: on_progress(0.4 + x * 0.6), job)
            return
        # 1차/2차 패스의 프레임 수가 같아야 함 (다르면 FFmpeg가 멈춤) -> 고정 프레임
        base = [*cat, "-map", "0:v", "-r", f"{fps:.3f}", "-fps_mode", "cfr"]
        if fd > 0:
            base += ["-vf", f"fade=t=in:st=0:d={fd:.2f},fade=t=out:st={max(0, total - fd):.2f}:d={fd:.2f}"]
        if has_a:
            base += ["-map", "0:a", "-af", post, "-c:a", "aac", "-b:a", "128k"]
        else:
            base += ["-an"]
        _final(base, out, target_mb, gpu, total, has_a, td, lambda x: on_progress(0.4 + x * 0.6), job)


def _final(base, out, target_mb, gpu, total, has_a, td, on_progress, job):
    """target_mb=0 이면 화질 우선. 목표를 넘으면 비트레이트를 낮춰 다시 인코딩."""
    tail = ["-pix_fmt", "yuv420p", "-movflags", "+faststart", out]
    if not target_mb:
        v = ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "21", "-b:v", "0"] if gpu \
            else ["-c:v", "libx264", "-preset", "slow", "-crf", "18"]
        _run([*base, *v, *tail], total, on_progress, job)
        return
    limit = target_mb * 1_000_000
    abr = 96 if has_a else 0
    kbps = int(limit * 0.97 * 8 / total / 1000) - abr
    best, best_size = os.path.join(td, "best.mp4"), 0
    for n in range(5):
        if kbps < 100:
            raise ValueError("목표 용량이 너무 작습니다. 길이를 줄이거나 용량을 늘려주세요.")
        b2 = [x if x != "128k" else f"{abr}k" for x in base]
        if gpu:
            _run([*b2, "-c:v", "h264_nvenc", "-preset", "p7", "-tune", "hq", "-rc", "vbr", "-multipass", "fullres",
                  "-spatial-aq", "1", "-temporal-aq", "1", "-rc-lookahead", "32", "-b:v", f"{kbps}k",
                  "-maxrate", f"{int(kbps * 1.25)}k", "-bufsize", f"{kbps * 2}k", *tail], total, on_progress, job)
        else:
            v = ["-c:v", "libx264", "-preset", "slower", "-b:v", f"{kbps}k", "-aq-mode", "3", "-rc-lookahead", "60",
                 "-passlogfile", os.path.join(td, "pass")]
            _run([*b2, *v, "-pass", "1", "-f", "null", os.devnull], total, lambda x: on_progress(x * 0.4), job)
            _run([*b2, *v, "-pass", "2", *tail], total, lambda x: on_progress(0.4 + x * 0.6), job)
        size = os.path.getsize(out)
        if size <= limit and size > best_size:
            shutil.copyfile(out, best); best_size = size
        if best_size and (n >= 2 or best_size >= limit * 0.94):
            break
        # 목표에 더 가깝게: 너무 크면 낮추고, 너무 작으면(여유가 많으면) 올려서 화질을 최대한 보존
        kbps = int((kbps + abr) * limit / size * 0.985) - abr
    if not best_size:
        raise RuntimeError("목표 용량을 맞추지 못했습니다. 해상도를 낮춰 다시 시도해주세요.")
    shutil.copyfile(best, out)


def find_silences(path, noise_db=-35, min_dur=0.6):
    """무음 구간 [(시작, 끝)] — silencedetect"""
    r = subprocess.run([find_ffmpeg(), "-hide_banner", "-i", path, "-vn", "-af", f"silencedetect=n={noise_db}dB:d={min_dur}",
                        "-f", "null", "-"], capture_output=True, encoding="utf-8", errors="replace", creationflags=NOWIN)
    st, out = None, []
    for line in r.stderr.splitlines():
        m = re.search(r"silence_start: (-?[\d.]+)", line)
        if m:
            st = max(0.0, float(m[1]))
        m = re.search(r"silence_end: ([\d.]+)", line)
        if m and st is not None:
            out.append((st, float(m[1]))); st = None
    return out
