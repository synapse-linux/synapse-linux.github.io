// SPDX-License-Identifier: MIT
// Canonical Structurizr C4 DSL matching the C4 Level 2 diagrams rendered on
// https://synapse-linux.github.io/ (index.html and layers.html).

workspace "Synapse Linux" "C4 Level 2 architecture of first-party application authority boundaries, bidirectional OCI/bootc semantic layers, multi-tier isolation (B3-B6), and the local AI stack (B7-B8)." {

    model {
        user = person "Workstation User" "Operates Synapse Linux via Wayland GUI or directly through SSH/TTY CLI and TUI."
        operator = person "Operator / Developer" "Authors declarative semantic layers, converts Docker/OCI images, manages kernels/sched_ext, and deploys hosts."

        dockerEcosystem = softwareSystem "Docker / Podman / OCI" "External container runtimes, registries, Containerfiles, and docker save tar archives." "External"
        targetHardware = softwareSystem "Target UEFI Hardware" "DMI-qualified machines (MacBook9,1, Strix Halo M5 & Flow Z13-KJP, DGX Spark) with GPT/ESP storage." "External"
        hostKernel = softwareSystem "Host Linux Kernel & KVM" "Linux kernel enforcing seccomp-BPF, NO_NEW_PRIVS, cgroups/netns, sched_ext, and KVM virtualization." "External"

        synapseApp = softwareSystem "Synapse First-Party Application" "4-stage architecture keeping operational authority outside graphical surfaces." {
            qmlSurface = container "Qt6 / QML Presentation" "Presentation-only UI supporting 64 pinned locales and synapse.graphical-plugin-manifest/v1 (A5); zero raw IPC or exec." "Qt6 QML / Quickshell"
            qtBridge = container "Typed Qt6 Bridge" "Owned adapter enforcing bounded I/O, schema validation, confirmation ownership, and typed QObject models." "C++17 / Qt6"
            cCore = container "Headless Authority Core" "Autonomous en_US CLI/TUI, plan/apply confirmation gates, CAS SHA-256, and atomic filesystem updates." "C11 / C17 Binary"
        }

        synapsePlatform = softwareSystem "Synapse OS & Deployment Platform" "Declarative semantic layer graph (17 layers, 12 compositions), bidirectional OCI engine (B0/B1), kernel/sched_ext control (K0/K1), and pre-verified Btrfs/Limine or atomic bootc deployment (B2)." {
            layerComposer = container "Semantic Layer Composer" "Resolves Git-tracked layer.toml graph (17 layers, 12 compositions; 12 layers in Z13-KJP desktop profile), enforces requires/provides/conflicts and overlay uniqueness, emits composition.lock.json." "Python 3 · compose-layers.py"
            ociEngine = container "OCI Layer Engine (B0/B1)" "Deterministic PAX export (mtime=0, Containerfile, SBOM) and fail-closed import-oci with whiteouts." "Python 3 · oci-layers.py"
            schedulerBroker = container "Scheduler Broker (K0/K1)" "Read-only sched_ext sysfs probe and plan/apply presets gated by kernel:sched_ext capability." "C17 · synapse-scheduler"
            installerHost = container "Installer & Atomic Host (B2)" "Verifies Ed25519 release/v2 and OCI blobs offline, enforces DMI/O_EXCL/planSha256, deploys bootc + composefs." "C17 · synapse-installer + bootc"
        }

        synapseIsolationAI = softwareSystem "Synapse Isolation & Local AI Stack (B3–B8)" "Honestly separated isolation tiers and deterministic local AI lifecycle management." {
            envManager = container "Dependency Isolation (B3)" "Pinned runtime environments keeping weights (:ro) and outputs (:rw) outside mutable envRoot; explicitly not a sandbox." "Python 3 · synapse-env"
            processSandbox = container "Process Sandbox (B4)" "Enforces NO_NEW_PRIVS, PR_SET_PDEATHSIG, seccomp-BPF, RLIMIT_*, FD sweep, env scrub, and pgid kill." "C17 · synapse-sandbox"
            sessionNet = container "Per-Session Network (B5)" "Per-shell/window fail-closed VPN, Thunderbolt, and Tor SOCKS5h + RFC 1929 stream isolation." "C11/C17 · synapse-settings"
            vmBroker = container "QEMU/KVM VM Broker (B6)" "EVP SHA-256-pinned images, deny-by-default host consents, zero-residual disposable teardown, honest non-claims." "C17 · synapse-vm"
            aiManager = container "Local AI Manager (B7)" "6 pinned YAML adapters (llama.cpp, vLLM, ComfyUI, ds4, gufo, synapse-lie), exclusive VRAM admission, loopback guard." "C17 · synapse-ai"
            downloadMgr = container "Model Download Engine (B8)" "4-stream parallel HTTP ranged downloader, Safetensors bundles, zombie-safe jobs, and USB/NAS sync." "C17 · sdm"
        }

        synapseContinuity = softwareSystem "Synapse Continuity Cross-Platform Suite" "Encrypted peer-to-peer continuity across Linux, Windows 10/11, and macOS 13+ (15-capability architecture, SYC4 Ed25519 + X25519 + ChaCha20-Poly1305)." {
            continuityDaemon = container "SYC4 Encrypted Peer Daemon" "Per-node 0600 Ed25519 identity, ephemeral X25519 + HKDF-SHA256 + ChaCha20-Poly1305 AEAD TCP listener (52419), consented transfer spool, and SHA-256 verification." "C17 · synapse-continuityd"
            continuityCli = container "Portable C17 Authority CLI" "Deterministic en_US CLI and versioned synapse.continuity.*/v1 JSON contracts across Linux, Windows, and macOS." "C17 · synapse-continuity"
            continuityQml = container "Linux Qt6 / QML Surface & Touch Deck" "6-section Desktop Panel + non-activating Auxiliary Touch Display with 64 pinned locales and live Synapse Theme (A5 v1)." "Qt6 QML · synapse-continuity-touch"
            continuityWin32 = container "Windows 10/11 Zero-DLL Native GUI" "Per-Monitor-V2 HiDPI Dark-Mode Win32 client + Zero-UAC User-Scope Setup & Uninstaller." "Win32 C17 · synapse-continuity-gui.exe"
        }

        // Authority Boundary relationships (index.html)
        user -> qmlSurface "Interacts with desktop UI" "Wayland / Input"
        user -> cCore "Runs CLI / TUI directly" "TTY / SSH · en_US"
        qmlSurface -> qtBridge "Binds typed projections" "Qt Properties / Signals"
        qtBridge -> cCore "Invokes fixed argv" "Versioned JSON /v1..v3"

        // Layers & OCI relationships (layers.html)
        operator -> layerComposer "Authors layers & plans changes" "CLI · synapse-layers"
        operator -> schedulerBroker "Probes & plans sched_ext presets" "CLI · synapse-scheduler"
        layerComposer -> ociEngine "Supplies lock & overlay trees" "composition.lock.json"
        ociEngine -> dockerEcosystem "Exports OCI Layout & Containerfile" "export-oci · PAX mtime=0"
        dockerEcosystem -> ociEngine "Imports OCI / docker save (fail-closed)" "import-oci · .wh.* whiteouts"
        ociEngine -> installerHost "Delivers signed OCI release bundle" "Ed25519 · release/v2"
        installerHost -> targetHardware "Applies atomic A/B/C generations" "bootc + composefs"

        // Isolation & Local AI Stack relationships (index.html)
        user -> aiManager "Starts & supervises local AI backends" "CLI · synapse-ai"
        user -> vmBroker "Plans & launches disposable/work VMs" "CLI · synapse-vm"
        downloadMgr -> aiManager "Supplies SHA-256 verified weights" "Read-only model store"
        aiManager -> envManager "Pins per-backend runtimes" "B3 · dependency-only"
        aiManager -> processSandbox "Confines worker processes" "B4 · seccomp + pgid"
        sessionNet -> hostKernel "Isolates shell/window egress" "VPN / TB / Tor SOCKS5h"
        processSandbox -> hostKernel "Applies kernel confinement" "NO_NEW_PRIVS / seccomp-BPF"
        vmBroker -> hostKernel "Launches hardened QEMU/KVM guests" "EVP SHA-256 + -sandbox on"

        // Synapse Continuity relationships (continuity/index.html & continuity/security.html)
        user -> continuityQml "Operates Linux desktop panel & touch deck" "Wayland / X11 / AppImage"
        user -> continuityWin32 "Operates Windows 10/11 desktop client" "Win32 Zero-DLL"
        continuityQml -> continuityCli "Reads & triggers JSON contracts" "Fixed argv · JSON /v1"
        continuityWin32 -> continuityCli "Reads & triggers JSON contracts" "CreateProcessW · JSON /v1"
        continuityCli -> continuityDaemon "Coordinates trust, spool & peer sessions" "SYC4 TCP 52419 / AF_UNIX"
    }

    views {
        container synapseApp "AuthorityBoundary" "C4 Level 2 Container diagram of the 4-stage Synapse first-party authority boundary (index.html)." {
            include user
            include *
            autoLayout lr
        }

        container synapseIsolationAI "IsolationAndAI" "C4 Level 2 Container diagram of the B3-B6 isolation ladder and B7-B8 local AI stack (index.html)." {
            include user hostKernel
            include *
            autoLayout lr
        }

        container synapsePlatform "LayersOCI" "C4 Level 2 Container diagram of Semantic Layers, bidirectional Docker/OCI conversion, and bootc deployment (layers.html)." {
            include operator dockerEcosystem targetHardware
            include *
            autoLayout lr
        }

        container synapseContinuity "ContinuityCrossPlatform" "C4 Level 2 Container diagram of Synapse Continuity across Linux, Windows 10/11, and macOS (continuity/index.html)." {
            include user
            include *
            autoLayout lr
        }
    }
}
