#!/bin/bash
# Watches ASUS platform profile changes and sends desktop notifications

PROFILE_PATH="/sys/firmware/acpi/platform_profile"
LAST_PROFILE=$(cat "$PROFILE_PATH")

declare -A ICONS
ICONS[quiet]="weather-snow-symbolic"
ICONS[balanced]="weather-clear-symbolic"
ICONS[performance]="weather-storm-symbolic"

declare -A LABELS
LABELS[quiet]="Silent Mode"
LABELS[balanced]="Balanced Mode"
LABELS[performance]="Performance Mode"

while true; do
    CURRENT=$(cat "$PROFILE_PATH")
    if [ "$CURRENT" != "$LAST_PROFILE" ]; then
        LABEL="${LABELS[$CURRENT]:-$CURRENT}"
        ICON="${ICONS[$CURRENT]:-dialog-information}"
        notify-send -i "$ICON" -h string:x-canonical-private-synchronous:asus-profile \
            "ASUS Profile" "$LABEL" -t 2000
        LAST_PROFILE="$CURRENT"
    fi
    sleep 0.3
done
