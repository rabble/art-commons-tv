#!/usr/bin/env python3
"""Generate Assets.xcassets + ArtCommonsTV.xcodeproj for tvOS and compile-verify with xcodebuild."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TVOS_DIR = ROOT / "platforms" / "apple-tv"
SRC_DIR = TVOS_DIR / "ArtCommonsTV"
ASSETS_SRC = ROOT / "docs" / "store-listings" / "assets" / "apple-tv"
XCASSETS = SRC_DIR / "Assets.xcassets"
PROJ_DIR = TVOS_DIR / "ArtCommonsTV.xcodeproj"


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def build_asset_catalog() -> None:
    if XCASSETS.exists():
        shutil.rmtree(XCASSETS)

    write_json(XCASSETS / "Contents.json", {"info": {"author": "xcode", "version": 1}})

    brand = XCASSETS / "App Icon & Top Shelf Image.brandassets"
    write_json(
        brand / "Contents.json",
        {
            "assets": [
                {
                    "filename": "App Icon - App Store.imagestack",
                    "idiom": "tv",
                    "role": "primary-app-icon",
                    "size": "1280x768",
                },
                {
                    "filename": "App Icon.imagestack",
                    "idiom": "tv",
                    "role": "primary-app-icon",
                    "size": "400x240",
                },
                {
                    "filename": "Top Shelf Image.imageset",
                    "idiom": "tv",
                    "role": "top-shelf-image",
                    "size": "1920x720",
                },
                {
                    "filename": "Top Shelf Image Wide.imageset",
                    "idiom": "tv",
                    "role": "top-shelf-image-wide",
                    "size": "2320x720",
                },
            ],
            "info": {"author": "xcode", "version": 1},
        },
    )

    def make_stack(stack_name: str, back_png: Path, front_png: Path) -> None:
        stack = brand / stack_name
        write_json(
            stack / "Contents.json",
            {
                "info": {"author": "xcode", "version": 1},
                "layers": [
                    {"filename": "Front.imagestacklayer"},
                    {"filename": "Back.imagestacklayer"},
                ],
            },
        )
        for layer_name, src_img in (("Front", front_png), ("Back", back_png)):
            layer = stack / f"{layer_name}.imagestacklayer"
            write_json(layer / "Contents.json", {"info": {"author": "xcode", "version": 1}})
            imgset = layer / "Content.imageset"
            imgset.mkdir(parents=True, exist_ok=True)
            dst_name = f"{layer_name.lower()}.png"
            shutil.copy2(src_img, imgset / dst_name)
            write_json(
                imgset / "Contents.json",
                {
                    "images": [{"filename": dst_name, "idiom": "tv", "scale": "1x"}],
                    "info": {"author": "xcode", "version": 1},
                },
            )

    make_stack(
        "App Icon.imagestack",
        ASSETS_SRC / "app-icon-back-400x240.png",
        ASSETS_SRC / "app-icon-front-400x240.png",
    )
    make_stack(
        "App Icon - App Store.imagestack",
        ASSETS_SRC / "app-icon-back-1280x768.png",
        ASSETS_SRC / "app-icon-front-1280x768.png",
    )

    for set_name, src_img in (
        ("Top Shelf Image.imageset", ASSETS_SRC / "top-shelf-1920x720.png"),
        ("Top Shelf Image Wide.imageset", ASSETS_SRC / "top-shelf-wide-2320x720.png"),
    ):
        imgset = brand / set_name
        imgset.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_img, imgset / "top-shelf.png")
        write_json(
            imgset / "Contents.json",
            {
                "images": [{"filename": "top-shelf.png", "idiom": "tv", "scale": "1x"}],
                "info": {"author": "xcode", "version": 1},
            },
        )


def write_xcodeproj() -> None:
    PROJ_DIR.mkdir(parents=True, exist_ok=True)
    schemes_dir = PROJ_DIR / "xcshareddata" / "xcschemes"
    schemes_dir.mkdir(parents=True, exist_ok=True)

    pbxproj = """// !$*UTF8*$!
{
	archiveVersion = 1;
	classes = {
	};
	objectVersion = 56;
	objects = {

/* Begin PBXBuildFile section */
		AA0000010000000000000001 /* ArtCommonsTVApp.swift in Sources */ = {isa = PBXBuildFile; fileRef = BB0000010000000000000001 /* ArtCommonsTVApp.swift */; };
		AA0000020000000000000001 /* Models.swift in Sources */ = {isa = PBXBuildFile; fileRef = BB0000020000000000000001 /* Models.swift */; };
		AA0000030000000000000001 /* GalleryStore.swift in Sources */ = {isa = PBXBuildFile; fileRef = BB0000030000000000000001 /* GalleryStore.swift */; };
		AA0000040000000000000001 /* ContentView.swift in Sources */ = {isa = PBXBuildFile; fileRef = BB0000040000000000000001 /* ContentView.swift */; };
		AA0000050000000000000001 /* PlacardOverlayView.swift in Sources */ = {isa = PBXBuildFile; fileRef = BB0000050000000000000001 /* PlacardOverlayView.swift */; };
		AA0000060000000000000001 /* ShelfOverlayView.swift in Sources */ = {isa = PBXBuildFile; fileRef = BB0000060000000000000001 /* ShelfOverlayView.swift */; };
		AA0000070000000000000001 /* Assets.xcassets in Resources */ = {isa = PBXBuildFile; fileRef = BB0000070000000000000001 /* Assets.xcassets */; };
		AA0000080000000000000001 /* starter-catalog.json in Resources */ = {isa = PBXBuildFile; fileRef = BB0000080000000000000001 /* starter-catalog.json */; };
/* End PBXBuildFile section */

/* Begin PBXFileReference section */
		BB0000000000000000000001 /* ArtCommonsTV.app */ = {isa = PBXFileReference; explicitFileType = wrapper.application; includeInIndex = 0; path = ArtCommonsTV.app; sourceTree = BUILT_PRODUCTS_DIR; };
		BB0000010000000000000001 /* ArtCommonsTVApp.swift */ = {isa = PBXFileReference; lastKnownFileType = sourcecode.swift; path = ArtCommonsTVApp.swift; sourceTree = "<group>"; };
		BB0000020000000000000001 /* Models.swift */ = {isa = PBXFileReference; lastKnownFileType = sourcecode.swift; path = Models.swift; sourceTree = "<group>"; };
		BB0000030000000000000001 /* GalleryStore.swift */ = {isa = PBXFileReference; lastKnownFileType = sourcecode.swift; path = GalleryStore.swift; sourceTree = "<group>"; };
		BB0000040000000000000001 /* ContentView.swift */ = {isa = PBXFileReference; lastKnownFileType = sourcecode.swift; path = ContentView.swift; sourceTree = "<group>"; };
		BB0000050000000000000001 /* PlacardOverlayView.swift */ = {isa = PBXFileReference; lastKnownFileType = sourcecode.swift; path = PlacardOverlayView.swift; sourceTree = "<group>"; };
		BB0000060000000000000001 /* ShelfOverlayView.swift */ = {isa = PBXFileReference; lastKnownFileType = sourcecode.swift; path = ShelfOverlayView.swift; sourceTree = "<group>"; };
		BB0000070000000000000001 /* Assets.xcassets */ = {isa = PBXFileReference; lastKnownFileType = folder.assetcatalog; path = Assets.xcassets; sourceTree = "<group>"; };
		BB0000080000000000000001 /* starter-catalog.json */ = {isa = PBXFileReference; lastKnownFileType = text.json; path = "starter-catalog.json"; sourceTree = "<group>"; };
		BB0000090000000000000001 /* Info.plist */ = {isa = PBXFileReference; lastKnownFileType = text.plist.xml; path = Info.plist; sourceTree = "<group>"; };
/* End PBXFileReference section */

/* Begin PBXFrameworksBuildPhase section */
		CC0000010000000000000001 /* Frameworks */ = {
			isa = PBXFrameworksBuildPhase;
			buildActionMask = 2147483647;
			files = (
			);
			runOnlyForDeploymentPostprocessing = 0;
		};
/* End PBXFrameworksBuildPhase section */

/* Begin PBXGroup section */
		DD0000010000000000000001 = {
			isa = PBXGroup;
			children = (
				DD0000020000000000000001 /* ArtCommonsTV */,
				DD0000030000000000000001 /* Products */,
			);
			sourceTree = "<group>";
		};
		DD0000020000000000000001 /* ArtCommonsTV */ = {
			isa = PBXGroup;
			children = (
				BB0000010000000000000001 /* ArtCommonsTVApp.swift */,
				BB0000020000000000000001 /* Models.swift */,
				BB0000030000000000000001 /* GalleryStore.swift */,
				BB0000040000000000000001 /* ContentView.swift */,
				BB0000050000000000000001 /* PlacardOverlayView.swift */,
				BB0000060000000000000001 /* ShelfOverlayView.swift */,
				BB0000070000000000000001 /* Assets.xcassets */,
				BB0000080000000000000001 /* starter-catalog.json */,
				BB0000090000000000000001 /* Info.plist */,
			);
			path = ArtCommonsTV;
			sourceTree = "<group>";
		};
		DD0000030000000000000001 /* Products */ = {
			isa = PBXGroup;
			children = (
				BB0000000000000000000001 /* ArtCommonsTV.app */,
			);
			name = Products;
			sourceTree = "<group>";
		};
/* End PBXGroup section */

/* Begin PBXNativeTarget section */
		EE0000010000000000000001 /* ArtCommonsTV */ = {
			isa = PBXNativeTarget;
			buildConfigurationList = FF0000020000000000000001 /* Build configuration list for PBXNativeTarget "ArtCommonsTV" */;
			buildPhases = (
				EE0000020000000000000001 /* Sources */,
				CC0000010000000000000001 /* Frameworks */,
				EE0000030000000000000001 /* Resources */,
			);
			buildRules = (
			);
			dependencies = (
			);
			name = ArtCommonsTV;
			productName = ArtCommonsTV;
			productReference = BB0000000000000000000001 /* ArtCommonsTV.app */;
			productType = "com.apple.product-type.application";
		};
/* End PBXNativeTarget section */

/* Begin PBXProject section */
		EE0000000000000000000001 /* Project object */ = {
			isa = PBXProject;
			attributes = {
				BuildIndependentTargetsInParallel = 1;
				LastSwiftUpdateCheck = 1600;
				LastUpgradeCheck = 1600;
			};
			buildConfigurationList = FF0000010000000000000001 /* Build configuration list for PBXProject "ArtCommonsTV" */;
			compatibilityVersion = "Xcode 14.0";
			developmentRegion = en;
			hasScannedForEncodings = 0;
			knownRegions = (
				en,
				Base,
			);
			mainGroup = DD0000010000000000000001;
			productRefGroup = DD0000030000000000000001 /* Products */;
			projectDirPath = "";
			projectRoot = "";
			targets = (
				EE0000010000000000000001 /* ArtCommonsTV */,
			);
		};
/* End PBXProject section */

/* Begin PBXResourcesBuildPhase section */
		EE0000030000000000000001 /* Resources */ = {
			isa = PBXResourcesBuildPhase;
			buildActionMask = 2147483647;
			files = (
				AA0000070000000000000001 /* Assets.xcassets in Resources */,
				AA0000080000000000000001 /* starter-catalog.json in Resources */,
			);
			runOnlyForDeploymentPostprocessing = 0;
		};
/* End PBXResourcesBuildPhase section */

/* Begin PBXSourcesBuildPhase section */
		EE0000020000000000000001 /* Sources */ = {
			isa = PBXSourcesBuildPhase;
			buildActionMask = 2147483647;
			files = (
				AA0000010000000000000001 /* ArtCommonsTVApp.swift in Sources */,
				AA0000020000000000000001 /* Models.swift in Sources */,
				AA0000030000000000000001 /* GalleryStore.swift in Sources */,
				AA0000040000000000000001 /* ContentView.swift in Sources */,
				AA0000050000000000000001 /* PlacardOverlayView.swift in Sources */,
				AA0000060000000000000001 /* ShelfOverlayView.swift in Sources */,
			);
			runOnlyForDeploymentPostprocessing = 0;
		};
/* End PBXSourcesBuildPhase section */

/* Begin XCBuildConfiguration section */
		FF0000110000000000000001 /* Debug */ = {
			isa = XCBuildConfiguration;
			buildSettings = {
				ALWAYS_SEARCH_USER_PATHS = NO;
				CLANG_ENABLE_MODULES = YES;
				COPY_PHASE_STRIP = NO;
				DEBUG_INFORMATION_FORMAT = dwarf;
				ENABLE_STRICT_OBJC_MSGSEND = YES;
				GCC_DYNAMIC_NO_PIC = NO;
				GCC_OPTIMIZATION_LEVEL = 0;
				MTL_ENABLE_DEBUG_INFO = INCLUDE_SOURCE;
				ONLY_ACTIVE_ARCH = YES;
				SDKROOT = appletvos;
				SWIFT_ACTIVE_COMPILATION_CONDITIONS = DEBUG;
				SWIFT_OPTIMIZATION_LEVEL = "-Onone";
				SWIFT_VERSION = 5.0;
				TARGETED_DEVICE_FAMILY = 3;
				TVOS_DEPLOYMENT_TARGET = 17.0;
			};
			name = Debug;
		};
		FF0000120000000000000001 /* Release */ = {
			isa = XCBuildConfiguration;
			buildSettings = {
				ALWAYS_SEARCH_USER_PATHS = NO;
				CLANG_ENABLE_MODULES = YES;
				COPY_PHASE_STRIP = NO;
				DEBUG_INFORMATION_FORMAT = "dwarf-with-dsym";
				ENABLE_NS_ASSERTIONS = NO;
				ENABLE_STRICT_OBJC_MSGSEND = YES;
				MTL_ENABLE_DEBUG_INFO = NO;
				SDKROOT = appletvos;
				SWIFT_COMPILATION_MODE = wholemodule;
				SWIFT_OPTIMIZATION_LEVEL = "-O";
				SWIFT_VERSION = 5.0;
				TARGETED_DEVICE_FAMILY = 3;
				TVOS_DEPLOYMENT_TARGET = 17.0;
				VALIDATE_PRODUCT = YES;
			};
			name = Release;
		};
		FF0000210000000000000001 /* Debug */ = {
			isa = XCBuildConfiguration;
			buildSettings = {
				ASSETCATALOG_COMPILER_APPICON_NAME = "App Icon & Top Shelf Image";
				CODE_SIGN_STYLE = Automatic;
				CURRENT_PROJECT_VERSION = 1;
				INFOPLIST_FILE = ArtCommonsTV/Info.plist;
				LD_RUNPATH_SEARCH_PATHS = (
					"$(inherited)",
					"@executable_path/Frameworks",
				);
				MARKETING_VERSION = 1.0.0;
				PRODUCT_BUNDLE_IDENTIFIER = com.rabblelabs.artcommonstv;
				PRODUCT_NAME = "$(TARGET_NAME)";
				SWIFT_EMIT_LOC_STRINGS = YES;
			};
			name = Debug;
		};
		FF0000220000000000000001 /* Release */ = {
			isa = XCBuildConfiguration;
			buildSettings = {
				ASSETCATALOG_COMPILER_APPICON_NAME = "App Icon & Top Shelf Image";
				CODE_SIGN_STYLE = Automatic;
				CURRENT_PROJECT_VERSION = 1;
				INFOPLIST_FILE = ArtCommonsTV/Info.plist;
				LD_RUNPATH_SEARCH_PATHS = (
					"$(inherited)",
					"@executable_path/Frameworks",
				);
				MARKETING_VERSION = 1.0.0;
				PRODUCT_BUNDLE_IDENTIFIER = com.rabblelabs.artcommonstv;
				PRODUCT_NAME = "$(TARGET_NAME)";
				SWIFT_EMIT_LOC_STRINGS = YES;
			};
			name = Release;
		};
/* End XCBuildConfiguration section */

/* Begin XCConfigurationList section */
		FF0000010000000000000001 /* Build configuration list for PBXProject "ArtCommonsTV" */ = {
			isa = XCConfigurationList;
			buildConfigurations = (
				FF0000110000000000000001 /* Debug */,
				FF0000120000000000000001 /* Release */,
			);
			defaultConfigurationIsVisible = 0;
			defaultConfigurationName = Release;
		};
		FF0000020000000000000001 /* Build configuration list for PBXNativeTarget "ArtCommonsTV" */ = {
			isa = XCConfigurationList;
			buildConfigurations = (
				FF0000210000000000000001 /* Debug */,
				FF0000220000000000000001 /* Release */,
			);
			defaultConfigurationIsVisible = 0;
			defaultConfigurationName = Release;
		};
/* End XCConfigurationList section */
	};
	rootObject = EE0000000000000000000001 /* Project object */;
}
"""
    (PROJ_DIR / "project.pbxproj").write_text(pbxproj, encoding="utf-8")

    scheme = """<?xml version="1.0" encoding="UTF-8"?>
<Scheme
   LastUpgradeVersion = "1600"
   version = "1.7">
   <BuildAction
      parallelizeBuildables = "YES"
      buildImplicitDependencies = "YES">
      <BuildActionEntries>
         <BuildActionEntry
            buildForTesting = "YES"
            buildForRunning = "YES"
            buildForProfiling = "YES"
            buildForArchiving = "YES"
            buildForAnalyzing = "YES">
            <BuildableReference
               BuildableIdentifier = "primary"
               BlueprintIdentifier = "EE0000010000000000000001"
               BuildableName = "ArtCommonsTV.app"
               BlueprintName = "ArtCommonsTV"
               ReferencedContainer = "container:ArtCommonsTV.xcodeproj">
            </BuildableReference>
         </BuildActionEntry>
      </BuildActionEntries>
   </BuildAction>
   <LaunchAction
      buildConfiguration = "Debug"
      selectedDebuggerIdentifier = "Xcode.DebuggerFoundation.Debugger.LLDB"
      selectedLauncherIdentifier = "Xcode.DebuggerFoundation.Launcher.LLDB"
      launchStyle = "0"
      useCustomWorkingDirectory = "NO"
      ignoresPersistentStateOnLaunch = "NO"
      debugDocumentVersioning = "YES"
      allowLocationSimulation = "YES">
      <BuildableProductRunnable
         runnableDebuggingMode = "0">
         <BuildableReference
            BuildableIdentifier = "primary"
            BlueprintIdentifier = "EE0000010000000000000001"
            BuildableName = "ArtCommonsTV.app"
            BlueprintName = "ArtCommonsTV"
            ReferencedContainer = "container:ArtCommonsTV.xcodeproj">
         </BuildableReference>
      </BuildableProductRunnable>
   </LaunchAction>
   <ArchiveAction
      buildConfiguration = "Release"
      revealArchiveInOrganizer = "YES">
   </ArchiveAction>
</Scheme>
"""
    (schemes_dir / "ArtCommonsTV.xcscheme").write_text(scheme, encoding="utf-8")


def main() -> None:
    shutil.copy2(ROOT / "shared" / "catalog" / "starter-catalog.json", SRC_DIR / "starter-catalog.json")
    build_asset_catalog()
    write_xcodeproj()
    print(f"Generated {PROJ_DIR} and {XCASSETS}")

    if "--no-build" in sys.argv:
        return

    derived = ROOT / "build" / "apple-tv-derived"
    for label, sdk, extra in (
        ("tvOS Simulator", "appletvsimulator", ["-destination", "generic/platform=tvOS Simulator"]),
        ("tvOS Device (arm64)", "appletvos", ["-destination", "generic/platform=tvOS", "CODE_SIGNING_ALLOWED=NO"]),
    ):
        print(f"==> Building ArtCommonsTV for {label}...")
        cmd = [
            "xcodebuild",
            "-project",
            str(PROJ_DIR),
            "-scheme",
            "ArtCommonsTV",
            "-configuration",
            "Release",
            "-sdk",
            sdk,
            "-derivedDataPath",
            str(derived),
            *extra,
            "build",
        ]
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode != 0:
            print(res.stdout[-4000:])
            print(res.stderr[-4000:], file=sys.stderr)
            raise SystemExit(res.returncode)
        print(f"OK: {label} built cleanly!")


if __name__ == "__main__":
    main()
