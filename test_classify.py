#!/usr/bin/env python3
"""Offline test of the classifier against real repos (name + real description,
topics omitted — the API path supplies topics and only helps). Asserts the
category each should land in and reports mismatches."""
import json, os
from categorize_stars import classify

known = json.load(open(os.path.join(os.path.dirname(__file__), "known.json")))

# (full_name, description, expected_category)
CASES = [
 ("anomalyco/opencode","The open source coding agent.","Coding Agents"),
 ("Aider-AI/aider","aider is AI pair programming in your terminal","Coding Agents"),
 ("MoonshotAI/kimi-cli","Kimi Code CLI is your next CLI agent.","Coding Agents"),
 ("mattpocock/skills","Skills for Real Engineers. Straight from my .agents directory.","Agent Skills"),
 ("hardikpandya/stop-slop","A skill file for removing AI tells from prose","Agent Skills"),
 ("volcengine/OpenViking","Self-evolving Context Database for AI Agents. Unify Agent Memory, Knowledge RAG and Skills.","AI Agent Infrastructure (Memory / Compute / Web Access)"),
 ("ChromeDevTools/chrome-devtools-mcp","Chrome DevTools for coding agents","Coding-Agent Tooling & Add-ons"),
 ("stablyai/orca","Orca is the ADE for working with a fleet of parallel agents. Run any coding agent","Agent Orchestration & Runtimes"),
 ("FlowiseAI/Flowise","Build AI Agents, Visually","AI Agent Frameworks & Platforms"),
 ("maximhq/bifrost","Fastest enterprise AI gateway (50x faster than LiteLLM) with adaptive load balancer","LLM Gateways & Routing"),
 ("lemonade-sdk/lemonade","Lemonade helps users discover and run local AI apps by serving optimized LLMs","LLM Serving & Local Inference"),
 ("FareedKhan-dev/train-llm-from-scratch","A straightforward method for training your LLM","LLM Training & Models"),
 ("meta-llama/llama3","The official Meta Llama 3 GitHub site","LLM Training & Models"),
 ("dottxt-ai/outlines","Structured Outputs","LLM / RAG Data Tooling"),
 ("microsoft/markitdown","Python tool for converting files and office documents to Markdown.","LLM / RAG Data Tooling"),
 ("cjpais/Handy","A free, open source, and extensible speech-to-text application","AI Voice & Speech"),
 ("huggingface/speech-to-speech","Build voice agents with open-source models","AI Voice & Speech"),
 ("abi/screenshot-to-code","Drop in a screenshot and convert it to clean code","AI Codegen & Doc/Slide Generation"),
 ("hugohe3/ppt-master","AI turns documents or topics into real, native PowerPoint decks","AI Codegen & Doc/Slide Generation"),
 ("lfnovo/open-notebook","An Open Source implementation of Notebook LM with more flexibility","AI Chat, Notebooks & Knowledge Apps"),
 ("nautechsystems/nautilus_trader","Production-grade Rust-native trading engine","Trading & Finance (AI)"),
 ("interviewstreet/hiring-agent","AI agent to evaluate and score resumes.","AI Domain Apps (Jobs / SEO / Intel)"),
 ("soxoj/maigret","Collect a dossier on a person by username from 3000+ sites","Security, Pentest & OSINT"),
 ("D4Vinci/Scrapling","An adaptive Web Scraping framework","Browser Automation & Scraping"),
 ("puppeteer/puppeteer","JavaScript API for Chrome and Firefox","Browser Automation & Scraping"),
 ("cemu-project/Cemu","Cemu - Wii U emulator","Emulators & Homebrew"),
 ("shadps4-emu/shadPS4","PlayStation 4 emulator for Windows, Linux, macOS and FreeBSD","Emulators & Homebrew"),
 ("wezterm/wezterm","A GPU-accelerated cross-platform terminal emulator and multiplexer","Developer Tools & CLI"),
 ("luanti-org/luanti","Luanti is an open source voxel game-creation platform","Games & Game Dev"),
 ("jrouwe/JoltPhysics","A multi core friendly rigid body physics and collision detection library","Games & Game Dev"),
 ("espressif/esp-dl","Espressif deep-learning library for AIoT applications","Hardware, Embedded & Robotics"),
 ("MCUdude/MegaCoreX","An Arduino hardware package for ATmega4809","Hardware, Embedded & Robotics"),
 ("commaai/openpilot","openpilot is an operating system for robotics.","Hardware, Embedded & Robotics"),
 ("holzschu/ios_system","Drop-in replacement for system() in iOS programs","iOS & Mobile Dev"),
 ("google/gvisor","Application Kernel for Containers","Containers & Virtualization"),
 ("apple/container","A tool for creating and running Linux containers using lightweight virtual machines","Containers & Virtualization"),
 ("torvalds/linux","Linux kernel source tree","Operating Systems & Kernels"),
 ("hyprwm/Hyprland","Hyprland is a highly customizable, dynamic tiling Wayland compositor","Operating Systems & Kernels"),
 ("hashicorp/terraform","Terraform enables you to safely and predictably create infrastructure","DevOps, Backend & Auth"),
 ("pocketbase/pocketbase","Open Source realtime backend in 1 file","DevOps, Backend & Auth"),
 ("qdrant/qdrant","Qdrant - High-performance, massive-scale Vector Database","Databases & Data Platforms"),
 ("tailscale/tailscale","The easiest, most secure way to use WireGuard and 2FA.","Networking & File Transfer"),
 ("schollz/croc","Easily and securely send things from one computer to another","Networking & File Transfer"),
 ("webtorrent/webtorrent","Streaming torrent client for the web","Media Downloaders & Streaming"),
 ("66HEX/frame","FFmpeg GUI","Media Downloaders & Streaming"),
 ("mattermost/mattermost","Mattermost is an open source platform for secure collaboration","Communication & Collaboration"),
 ("tabler/tabler","Tabler is free and open-source HTML Dashboard UI Kit built on Bootstrap","UI Kits, Icons & Design Tools"),
 ("aseprite/aseprite","Animated sprite editor & pixel art tool","UI Kits, Icons & Design Tools"),
 ("penpot/penpot","Penpot: The open-source design platform for Product teams","UI Kits, Icons & Design Tools"),
 ("advplyr/audiobookshelf","Self-hosted audiobook and podcast server","Self-Hosted / Homelab / Dashboards"),
 ("lissy93/dashy","A self-hostable personal dashboard built for you.","Self-Hosted / Homelab / Dashboards"),
 ("vercel/next.js","The React Framework","Web & App Frameworks"),
 ("oven-sh/bun","Incredibly fast JavaScript runtime, bundler, test runner","Web & App Frameworks"),
 ("bigskysoftware/htmx","high power tools for HTML","Web & App Frameworks"),
 ("simdjson/simdjson","Parsing gigabytes of JSON per second","Systems Libraries"),
 ("grpc/grpc","C++ based gRPC","Systems Libraries"),
 ("n0-computer/iroh","IP addresses break, dial keys instead. QUIC + NAT Traversal","Networking & File Transfer"),
 ("prettier/prettier","Prettier is an opinionated code formatter.","Developer Tools & CLI"),
 ("WerWolv/ImHex","A Hex Editor for Reverse Engineers","Developer Tools & CLI"),
 ("tensorflow/tensorflow","An Open Source Machine Learning Framework for Everyone","Machine Learning Frameworks"),
 ("ByteByteGoHq/system-design-101","Explain complex systems using visuals. Prepare for system design interviews","Learning, Courses & Awesome Lists"),
 ("public-apis/public-apis","A collective list of free APIs","Learning, Courses & Awesome Lists"),
 ("codecrafters-io/build-your-own-x","Master programming by recreating your favorite technologies from scratch.","Learning, Courses & Awesome Lists"),
 ("3b1b/manim","Animation engine for explanatory math videos","Math & Data Viz"),
 ("bitcoin/bitcoin","Bitcoin Core integration/staging tree","Blockchain"),
 ("opengeos/GeoLibre","A lightweight, cloud-native GIS platform","Geospatial & Mapping"),
]

fails = 0
for fn, desc, exp in CASES:
    got = classify({"full_name": fn, "description": desc, "topics": []}, known)
    ok = got == exp
    if not ok:
        fails += 1
        print(f"FAIL  {fn}\n   expected: {exp}\n   got     : {got}")
print(f"\n{len(CASES)-fails}/{len(CASES)} passed, {fails} failed.")
