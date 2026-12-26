// SPDX-License-Identifier: MIT
// Canonical Structurizr C4 DSL matching the C4 Level 2 diagrams rendered on
// https://synapse-linux.github.io/ (index.html and layers.html).

workspace "Synapse Linux" "C4 Level 2 architecture of first-party application authority boundaries and bidirectional OCI/bootc semantic layers." {

    model {
        user = person "Workstation User" "Operates Synapse Linux via Wayland GUI or directly through SSH/TTY CLI and TUI."
        operator = person "Operator / Developer" "Authors declarative semantic layers, converts Docker/OCI images, signs releases, and deploys hosts."

        dockerEcosystem = softwareSystem "Docker / Podman / OCI" "External container runtimes, registries, Containerfiles, and docker save tar archives." "External"
        targetHardware = softwareSystem "Target UEFI Hardware" "DMI-qualified machines (MacBook9,1, Strix Halo M5 & Flow Z13-KJP, DGX Spark) with GPT/ESP storage." "External"

        synapseApp = softwareSystem "Synapse First-Party Application" "4-stage architecture keeping operational authority outside graphical surfaces." {
            qmlSurface = container "Qt6 / QML Presentation" "Presentation-only UI supporting 64 pinned locales and synapse.graphical-plugin-manifest/v1; zero raw IPC or exec." "Qt6 QML / Quickshell"
            qtBridge = container "Typed Qt6 Bridge" "Owned adapter enforcing bounded I/O, schema validation, confirmation ownership, and typed QObject models." "C++17 / Qt6"
            cCore = container "Headless Authority Core" "Autonomous en_US CLI/TUI, plan/apply confirmation gates, CAS SHA-256, and atomic filesystem updates." "C11 / C17 Binary"
        }

        synapsePlatform = softwareSystem "Synapse OS & Deployment Platform" "Declarative semantic layer graph, bidirectional OCI engine (B1), and atomic bootc deployment (B2)." {
            layerComposer = container "Semantic Layer Composer" "Resolves layer.toml graph, enforces requires/provides/conflicts and overlay uniqueness, emits composition.lock.json." "Python 3 · compose-layers.py"
            ociEngine = container "OCI Layer Engine (B1)" "Deterministic PAX export (mtime=0, Containerfile, SBOM) and fail-closed import-oci with whiteouts." "Python 3 · oci-layers.py"
            installerHost = container "Installer & Atomic Host (B2)" "Verifies Ed25519 release/v2 and OCI blobs offline, enforces DMI/O_EXCL/planSha256, deploys bootc + composefs." "C17 · synapse-installer + bootc"
        }

        // Authority Boundary relationships (index.html)
        user -> qmlSurface "Interacts with desktop UI" "Wayland / Input"
        user -> cCore "Runs CLI / TUI directly" "TTY / SSH · en_US"
        qmlSurface -> qtBridge "Binds typed projections" "Qt Properties / Signals"
        qtBridge -> cCore "Invokes fixed argv" "Versioned JSON /v1..v3"

        // Layers & OCI relationships (layers.html)
        operator -> layerComposer "Authors layers & plans changes" "CLI · synapse-layers"
        layerComposer -> ociEngine "Supplies lock & overlay trees" "composition.lock.json"
        ociEngine -> dockerEcosystem "Exports OCI Layout & Containerfile" "export-oci · PAX mtime=0"
        dockerEcosystem -> ociEngine "Imports OCI / docker save (fail-closed)" "import-oci · .wh.* whiteouts"
        ociEngine -> installerHost "Delivers signed OCI release bundle" "Ed25519 · release/v2"
        installerHost -> targetHardware "Applies atomic A/B/C generations" "bootc + composefs"
    }

    views {
        container synapseApp "AuthorityBoundary" "C4 Level 2 Container diagram of the 4-stage Synapse first-party authority boundary (index.html)." {
            include user
            include *
            autoLayout lr
        }

        container synapsePlatform "LayersOCI" "C4 Level 2 Container diagram of Semantic Layers, bidirectional Docker/OCI conversion, and bootc deployment (layers.html)." {
            include operator dockerEcosystem targetHardware
            include *
            autoLayout lr
        }
    }
}
