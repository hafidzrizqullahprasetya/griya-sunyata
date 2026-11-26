#!/bin/bash
# Package Griya Sunyata for macOS. Run on the Mac: ~/GriyaSunyata/package_mac.sh
UE="/Users/Shared/Epic Games/UE_5.8"
"$UE/Engine/Build/BatchFiles/RunUAT.sh" BuildCookRun -project="$HOME/GriyaSunyata/GriyaSunyata.uproject" -noP4 \
    -platform=Mac -clientconfig=Shipping -cook -stage -pak -iostore -compressed \
    -archive -archivedirectory="$HOME/GriyaSunyata_Build" -unattended -utf8output > "$HOME/GriyaSunyata/build.log" 2>&1
echo "EXIT $?" >> "$HOME/GriyaSunyata/build.log"
