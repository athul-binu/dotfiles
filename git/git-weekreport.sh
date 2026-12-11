#!/bin/sh
REPORT=$(git log --since="1 week ago" \
        --no-merges \
        --author="$(git config user.name)" \
        --pretty="%B<<<END>>>")

# pipe into AWK separately to avoid quoting hell
REPORT=$(printf "%s\n" "$REPORT" | awk '
# Save current commit when reaching delimiter
/<<<END>>>/ {
    if (current_type != "" && current_msg != "") {
        count[current_type]++
        commits[current_type, count[current_type]] = current_msg
    }
    current_type=""
    current_msg=""
    saw_first_line = 0
    next
}

# Skip blank lines until first content line
(current_type == "" && $0 ~ /^$/) { next }

# Detect type from first non-blank line
saw_first_line == 0 {
    if ($0 ~ /^feat/)     current_type="feat"
    else if ($0 ~ /^fix/) current_type="fix"
    else if ($0 ~ /^chore/) current_type="chore"
    else if ($0 ~ /^docs/) current_type="docs"
    else if ($0 ~ /^refactor/) current_type="refactor"
    else if ($0 ~ /^style/) current_type="style"
    else if ($0 ~ /^test/) current_type="test"
    else if ($0 ~ /^perf/) current_type="perf"
    else if ($0 ~ /^ci/) current_type="ci"
    else if ($0 ~ /^build/) current_type="build"

    # Strip prefix like "feat:" etc.
    sub(/^[a-zA-Z]+[: ]*/, "", $0)

    saw_first_line = 1
}

# Accumulate message
{
    if (current_msg == "")
        current_msg = $0
    else
        current_msg = current_msg "\n" $0
}

# AFTER reading entire input, save last commit
END {
    if (current_type != "" && current_msg != "") {
        count[current_type]++
        commits[current_type, count[current_type]] = current_msg
    }

    split("feat fix chore docs refactor style test perf ci build", types)

    for (i in types) {
        t = types[i]
        if (count[t] > 0) {
            print "### " t
            for (c = 1; c <= count[t]; c++) {
                printf "* %s\n\n", commits[t, c]
            }
        }
    }
}')

echo "$REPORT"
