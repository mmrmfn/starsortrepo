#!/usr/bin/env python3
"""
categorize_stars.py
Fetch a GitHub user's starred repos and sort every one into a single category,
writing STARS.md (human-readable) and stars.json (machine-readable).

Fetching:
  * With a token (env GITHUB_TOKEN or --token): GitHub REST API, no rate-limit pain.
  * Without a token: falls back to scraping the public stars HTML page.

Overrides:
  * known.json next to this script, shape {"owner/repo": "Category"}, always wins
    over the keyword rules. This is where your manual corrections live.

Stdlib only. No pip installs.
"""
import os, re, sys, json, html as htmllib, argparse, time, ssl
import urllib.request, urllib.parse

UA = "Mozilla/5.0 (compatible; star-categorizer/1.0)"

# Works behind a proxy that uses a custom CA bundle; harmless everywhere else
# (e.g. GitHub Actions, where the path simply doesn't exist).
_CA = "/root/.ccr/ca-bundle.crt"
_CTX = ssl.create_default_context(cafile=_CA) if os.path.exists(_CA) else ssl.create_default_context()


def _get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60, context=_CTX) as r:
        return r.read().decode("utf-8", "replace"), r.headers


# ----------------------------- fetching --------------------------------------
def fetch_api(user, token):
    repos, page = [], 1
    while True:
        url = (f"https://api.github.com/users/{urllib.parse.quote(user)}"
               f"/starred?per_page=100&page={page}")
        body, _ = _get(url, {"User-Agent": UA,
                             "Accept": "application/vnd.github+json",
                             "Authorization": f"Bearer {token}",
                             "X-GitHub-Api-Version": "2022-11-28"})
        data = json.loads(body)
        if not isinstance(data, list):
            raise RuntimeError("GitHub API error: " + str(data.get("message", "unknown")))
        if not data:
            break
        for r in data:
            repos.append({"full_name": r["full_name"],
                          "description": r.get("description") or "",
                          "language": r.get("language"),
                          "topics": r.get("topics") or [],
                          "url": r.get("html_url") or f"https://github.com/{r['full_name']}"})
        if len(data) < 100:
            break
        page += 1
    return repos


def _last(pattern, text, flags=0):
    ms = list(re.finditer(pattern, text, flags))
    return ms[-1] if ms else None


def fetch_html(user):
    """No-token fallback: parse the public stars page. Repos are anchored on
    their reliable /owner/repo/stargazers link; metadata is read from the slice
    of HTML belonging to that repo (bounded by the previous repo's anchor)."""
    repos, seen = [], set()
    url = f"https://github.com/{urllib.parse.quote(user)}?tab=stars"
    while url:
        body, _ = _get(url)
        anchors = list(re.finditer(r'href="/([^"/]+/[^"/]+)/stargazers"', body))
        prev = 0
        for a in anchors:
            fn = a.group(1).strip("/")
            seg = body[prev:a.end()]
            prev = a.end()
            if fn.count("/") != 1 or fn in seen:
                continue
            seen.add(fn)
            dm = _last(r'itemprop="description">\s*(.*?)\s*</p>', seg, re.S)
            desc = htmllib.unescape(re.sub(r"\s+", " ", dm.group(1))).strip() if dm else ""
            lm = _last(r'itemprop="programmingLanguage">([^<]+)<', seg)
            topics = [t.strip() for t in
                      re.findall(r'class="topic-tag[^"]*"[^>]*>\s*([^<]+?)\s*<', seg)]
            repos.append({"full_name": fn, "description": desc,
                          "language": lm.group(1).strip() if lm else None,
                          "topics": topics, "url": f"https://github.com/{fn}"})
        nm = re.search(r'href="([^"]*?[?&]after=[^"]*?)"[^>]*>\s*Next', body)
        url = htmllib.unescape(nm.group(1)) if nm else None
        if url and url.startswith("/"):
            url = "https://github.com" + url
        if url:
            time.sleep(0.5)
    return repos


# ----------------------------- classification --------------------------------
# First rule whose ANY keyword appears (in "owner/repo + description + topics",
# lowercased) wins. Order matters: most specific/identity-bearing rules first.
# Tune freely — add keywords, reorder, or (better) pin exact repos in known.json.
RULES = [
    ("Coding Agents", [
        "/aider", "aider is", "pair programming", "pair programmer",
        "anomalyco/opencode", "the open source coding agent", "/openclaude",
        "openinterpreter", "/jcode", "earendil-works/pi", "/pi-web",
        "prime-agent", "kimi-cli", "kimi-code", "oh-my-pi", "continuedev/continue",
        "zoo-code", "coding agent with", "next cli agent", "solves github issues"]),
    ("Agent Skills", [
        "agent skill", "agent-skills", "skills for", "skill for", "skill to",
        "skill file", "skill that",
        ".agents", "claude skill", "claude-skills", "skillopt", "skillspector",
        "/skills", "awesome-claude-skills", "ui-skills", "-skill", "good taste",
        "ai tells", "ai-generated writing", "makes your ai harness better",
        "ai slop", "slop from"]),
    ("Coding-Agent Tooling & Add-ons", [
        "coding agent", "claude code plugin", "chrome devtools for", "copilot agent",
        "command guard", "dangerous git", "memory upgrade for your coding",
        "knowledge graph", "coding agents", "compress tool outputs"]),
    ("Agent Orchestration & Runtimes", [
        "fleet of parallel agents", "run any coding agent", "runtime your coding",
        "ade for"]),
    ("AI Agent Infrastructure (Memory / Compute / Web Access)", [
        "agent memory", "memory hub for ai agents", "context database for ai",
        "give your agent a computer", "operating system as a library",
        "browser for ai agents", "in-page gui agent", "memory platform for agents",
        "agent workspace", "long horizon agents", "eyes to see the",
        "persistent", "memory for ai agents", "control your phone",
        "computer-use", "drive your ios", "devices in the cloud"]),
    ("AI Agent Frameworks & Platforms", [
        "build ai agents", "ai agent framework", "autonomous language agents",
        "manage agents at work", "chief agent operator", "multi-agent",
        "augmenting humans using ai", "ai agent assistant", "the agent that grows",
        "visually"]),
    ("LLM Gateways & Routing", [
        "ai gateway", "route traffic across models", "free llm providers",
        "model endpoints", "one endpoint", "load balancer"]),
    ("LLM Serving & Local Inference", [
        "inference server", "local ai", "local llm", "foundation model for tiny",
        "ai server", "serving optimized llms", "ai platform - ai chat", "run local",
        "inference engine", "inference framework", "1-bit llm", "on-device",
        "moe model", "deploying ai inference", "consumer devices"]),
    ("LLM Training & Models", [
        "train a", "train your llm", "training your llm", "fine-tuning", "fine tune",
        "censorship removal", "meta llama", "/olmo", "train-llm-from-scratch",
        "nanochat", "modeling, training", "64m-parameter"]),
    ("LLM / RAG Data Tooling", [
        "structured outputs", "document parser", "converting files", "to markdown",
        "rag chunks"]),
    ("AI Voice & Speech", [
        "speech to text", "text to speech", "speech-to-text", "text-to-speech",
        "speech-to-speech", "voice clon",
        "voice ai", "voice studio", "voice agents", "dictation", " stt", "tts",
        "voicebox", "vibevoice"]),
    ("AI Video & Media", [
        "video production", "edit videos", "watch any video", "ai video",
        "downloads, extracts frames", "video generative", "video generation",
        "diffusion model"]),
    ("AI Codegen & Doc/Slide Generation", [
        "screenshot to code", "screenshot and convert", "app generation platform",
        "powerpoint", "native powerpoint", "turns documents or topics"]),
    ("AI Chat, Notebooks & Knowledge Apps", [
        "notebook lm", "notebooklm", "ai chat", "chatbot", "unified workspace for teams",
        "markdown knowledge", "ai memory"]),
    ("Trading & Finance (AI)", [
        "trading", "quant", "stock analysis", "量化"]),
    ("AI Domain Apps (Jobs / SEO / Intel)", [
        "resume", "job search", "job application", "seo", "semrush", "ahrefs",
        "global intelligence", "news aggregation", "geopolitical", "satellite simulator",
        "evaluate and score"]),
    ("Security, Pentest & OSINT", [
        "osint", "penetration testing", "malware", "phishing", "password",
        "collect a dossier", "webcam", "unfair advantage", "stealth chromium",
        "all-in-one osint", "reverse engineering", "forensics of mobile",
        "vulnerability scanner", "red team", "hacking agent"]),
    ("Browser Automation & Scraping", [
        "anti-detect", "bot detection", "web scraping", "scraping framework",
        "headless browser", "playwright replacement", "puppeteer",
        "chrome and firefox", "browser designed for ai"]),
    ("Emulators & Homebrew", [
        "emulator for", "wii u", "playstation 4", "ps4 ", "ps5", "nintendo",
        "homebrew", " cemu", "gameboy", "game boy"]),
    ("Games & Game Dev", [
        "voxel", "minecraft", "physics", "collision detection", "entity component",
        " ecs", "pokémon", "pokemon", "game/engine", "game-creation", "rom hack",
        "johto"]),
    ("Hardware, Embedded & Robotics", [
        "arduino", "esp-dl", "aiot", "robotics", "ros 2", "wifi signals",
        "cad files", "driver assist", "atmega", "riscv", "risc-v"]),
    ("iOS & Mobile Dev", [
        "ipa file", "ios programs", "system() in ios", "app packages"]),
    ("Containers & Virtualization", [
        "containers", "lightweight virtual machines", "application kernel for containers"]),
    ("Operating Systems & Kernels", [
        "kernel", "operating system", "wayland compositor", "linux distro",
        "opinionated linux", "serenity"]),
    ("DevOps, Backend & Auth", [
        "terraform", "infrastructure", "deployment platform", "backend in 1 file",
        "realtime backend", "authentication and authorization", "developer platform",
        "webhooks", "self-hosted deployment"]),
    ("UI Kits, Icons & Design Tools", [
        "ui library", " icons", "dashboard ui kit", "design platform", "design tool",
        "pixel art", "sprite editor"]),
    ("Self-Hosted / Homelab / Dashboards", [
        "self-hosted", "self-hostable", "dashboard", "personal cloud",
        "home automation", "audiobook", "podcast server", "trip planner",
        "travel/trip", "offline-first", "feeds in one place"]),
    ("Databases & Data Platforms", [
        "vector database", "database diagram", "product analytics", "self-driving products"]),
    ("Networking & File Transfer", [
        "wireguard", "network diagnostic", "from one computer to another",
        "camera streaming", "nat traversal", "quic +"]),
    ("Media Downloaders & Streaming", [
        "torrent", "downloader", "download videos", "ffmpeg", "media downloader",
        "freedom to stream"]),
    ("Communication & Collaboration", [
        "secure collaboration", "hive mind communication", "mattermost"]),
    ("Web & App Frameworks", [
        "javascript runtime", "react framework", "web framework", "app framework",
        "fullstack app framework", "desktop and mobile applications",
        "build beautiful apps", "tools for html", "platform for the web"]),
    ("Systems Libraries", [
        "serialization", "logging library", "gui library", "grpc", "cryptokit",
        "calling c functions", "parsing gigabytes", "graphical user interface"]),
    ("Developer Tools & CLI", [
        "terminal", "profiler", "profiling", "hex editor", "code formatter",
        "file manager", "api client", "shell", "microbenchmark", "tmux", "worktrees",
        "git push", "remap", "debugger", "code editor", "package manager",
        "menu bar", "launcher", "library manager"]),
    ("Machine Learning Frameworks", [
        "machine learning framework"]),
    ("Learning, Courses & Awesome Lists", [
        "awesome", "course", "tutorial", "learn ", "from scratch", "hello world",
        "lessons", "interview", "guide", "google research", "microsoft ai",
        "machine learning systems", "recreating your favorite", "learning path",
        "specification effort", "guidance computer", "system design",
        "list of free", "free apis", "build-your-own"]),
    ("Geospatial & Mapping", ["gis platform", "geospatial"]),
    ("Math & Data Viz", ["animation engine for explanatory math"]),
    ("Blockchain", ["bitcoin", "blockchain"]),
]
CATCH_ALL = "Misc / Standalone"


def classify(repo, known):
    fn = repo["full_name"]
    if fn in known:
        return known[fn]
    hay = (fn + "\n" + (repo["description"] or "") + "\n" +
           " ".join(repo["topics"])).lower()
    for cat, keys in RULES:
        if any(k in hay for k in keys):
            return cat
    return CATCH_ALL


# ----------------------------- output ----------------------------------------
def build(repos, known):
    buckets = {}
    for r in repos:
        buckets.setdefault(classify(r, known), []).append(r)
    for v in buckets.values():
        v.sort(key=lambda r: r["full_name"].lower())
    return buckets


def write_outputs(buckets, total, md_path, json_path, user):
    order = sorted(buckets.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    today = time.strftime("%Y-%m-%d")
    lines = [f"# {user} — starred repos, categorized", "",
             f"*{total} repos across {len(buckets)} lists · updated {today} · "
             f"auto-generated by categorize_stars.py*", ""]
    # table of contents
    for cat, items in order:
        anchor = re.sub(r"[^a-z0-9]+", "-", cat.lower()).strip("-")
        lines.append(f"- [{cat}](#{anchor}) ({len(items)})")
    lines.append("")
    for cat, items in order:
        lines.append(f"## {cat} ({len(items)})")
        for r in items:
            d = (r["description"] or "").strip().replace("\n", " ")
            d = (d[:110] + "…") if len(d) > 110 else d
            suffix = f" — {d}" if d else ""
            lines.append(f"- [{r['full_name']}]({r['url']}){suffix}")
        lines.append("")
    with open(md_path, "w") as f:
        f.write("\n".join(lines))
    payload = {"user": user, "generated": today, "total": total,
               "categories": {cat: [r["full_name"] for r in items] for cat, items in order},
               "repos": {r["full_name"]: {"category": classify(r, {}) if False else cat,
                                          "description": r["description"],
                                          "language": r["language"],
                                          "url": r["url"]}
                         for cat, items in order for r in items}}
    with open(json_path, "w") as f:
        json.dump(payload, f, indent=2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default=os.environ.get("GITHUB_USER", "mmrmfn"))
    ap.add_argument("--token", default=os.environ.get("GITHUB_TOKEN", ""))
    ap.add_argument("--known", default=os.path.join(os.path.dirname(__file__), "known.json"))
    ap.add_argument("--out-md", default="STARS.md")
    ap.add_argument("--out-json", default="stars.json")
    a = ap.parse_args()

    known = {}
    if os.path.exists(a.known):
        known = json.load(open(a.known))

    if a.token:
        print(f"Fetching {a.user}'s stars via GitHub API…", file=sys.stderr)
        repos = fetch_api(a.user, a.token)
    else:
        print(f"No token — scraping {a.user}'s public stars page…", file=sys.stderr)
        repos = fetch_html(a.user)
    print(f"Fetched {len(repos)} starred repos.", file=sys.stderr)

    buckets = build(repos, known)
    write_outputs(buckets, len(repos), a.out_md, a.out_json, a.user)

    order = sorted(buckets.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    print(f"\n{len(repos)} repos -> {len(buckets)} categories", file=sys.stderr)
    for cat, items in order:
        print(f"  {len(items):3}  {cat}", file=sys.stderr)
    review = buckets.get(CATCH_ALL, [])
    if review:
        print(f"\nNeeds review ({len(review)} fell through to '{CATCH_ALL}'):", file=sys.stderr)
        for r in review:
            print(f"    {r['full_name']} — {(r['description'] or '')[:60]}", file=sys.stderr)


if __name__ == "__main__":
    main()
