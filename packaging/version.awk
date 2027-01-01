# Only a Debian version token can enter the generated Blood string.
NR == 1 {
    if ($1 != "ae7-linux" || $2 !~ /^\([0-9][0-9A-Za-z.+:~-]*\)$/ || $3 !~ /;$/) {
        print "invalid ae7-linux changelog header" > "/dev/stderr"
        exit 1
    }
    print "namespace ae7"
    printf "fn release_version() -> str { \"ae7-linux %s\\n\" }\n", substr($2, 2, length($2) - 2)
    exit
}
END {
    if (NR == 0) {
        print "empty ae7-linux changelog" > "/dev/stderr"
        exit 1
    }
}
