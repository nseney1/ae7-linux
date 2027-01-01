"""Add a dry graph binding only to the disposable one-period trial."""
from pathlib import Path

from period import candidate
from quality_build import prefix


def bound(code):
    code = candidate(code)
    start = "fn run_streams("
    signature = start + code.partition(start)[2].partition("fails { Error } {")[0] + "fails { Error } {"
    changes = (
        ("let source = Program {}", "let source = Program {}\n    let dry: Option<DryBinding> = .None"),
        ("source = selected_material(args[0], args[2], args[3], plan.rate)?",
         """source = selected_material(args[0], args[2], args[3], plan.rate)?
        let graph = read_dry_graph(source, plan)?
        report.push(graph.description)
        dry = .Some(move graph)"""),
        ("verify_program(source)?", """verify_program(source)?
    if dry is .Some(binding) { verify_dry_graph(binding, source, plan)? }"""),
        ("run_streams(readonly, review, plan, 32, source, mut meter)?",
         "bound_streams(dry, readonly, review, plan, 32, source, mut meter)?"),
        (signature, signature + """
    bound_streams(.None, readonly, review, plan, peak, source, mut meter)?
}

""" + signature.replace(start, "priv fn bound_streams(dry: Option<DryBinding>, ")),
        ("require_transfer_layout(layout)?", """require_transfer_layout(layout)?
            if dry is .Some(binding) { dry_layout(binding, layout)? }"""),
        ("fn guarded_transfer(review:", "fn guarded_transfer(dry: Option<DryBinding>, review:"),
        ("guarded_transfer(review, plan,", "guarded_transfer(dry, review, plan,"),
        ("if meter.destination is .Some(dest) { check_destination(dest)? }",
         """if meter.destination is .Some(dest) { check_destination(dest)? }
            if dry is .Some(binding) {
                check_stream(cancel, event)?
                let _ = program_file(source.path, source.source_format, source.frames, source, .Some(cancel)) catch {
                    Error { message } => fail Error { message: "fixture recheck: $message" }
                }
                verify_dry_graph(binding, source, plan)?
            }"""),
    )
    for old, new in changes:
        if code.count(old) != 1:
            raise ValueError("review dry fixture binding site")
        code = code.replace(old, new)
    return (code + "\n" + prefix("render", "// Restore the sign-extended")
            + Path(__file__).with_name("authority.blood.in").read_text())


def fresh(code):
    """Carry the original review timer through every guarded submission."""
    code = bound(code)
    declaration = "permit: Option<std.time.Timer>"
    timer = declaration+", "
    for old, new, sites in (
        ("let dry: Option<DryBinding> = .None",
         "let dry: Option<DryBinding> = .None\n    let " + declaration + " = .None", 1),
        ("} else { authorize(readonly, review, false, binding, expected)? }",
         "} else if dry.is_some() { permit = .Some(dry_response(readonly, review)?) }\n"
         "    else { authorize(readonly, review, false, binding, expected)? }", 1),
        ("bound_streams(.None,", "bound_streams(.None, .None,", 1),
        ("bound_streams(dry,", "bound_streams(permit, dry,", 1),
        ("dry: Option<DryBinding>, ", timer+"dry: Option<DryBinding>, ", 2),
        ("let handle = open_pcm(", "dry_current(permit)?\n            let handle = open_pcm(", 1),
        ("require_transfer_layout(layout)?", "dry_current(permit)?\n            require_transfer_layout(layout)?", 1),
        ("let ctl = activate_until(", "dry_current(permit)?\n    let ctl = activate_until(", 1),
        ("guarded_transfer(dry,", "guarded_transfer(permit, dry,", 1),
        ("fn exchange(plan:", "fn exchange("+timer+"plan:", 1),
        ("exchange(plan, mut output", "exchange(permit, plan, mut output", 1),
        ("fn playback_finished(handle:", "fn playback_finished("+timer+"handle:", 1),
        ("playback_finished(output.handle", "playback_finished(permit, output.handle", 1),
        ("-> bool needs { Pcm, Alsa, Interrupt }", "-> bool needs { Pcm, Alsa, Interrupt, std.sys.Clock }", 1),
        ("fn check_stream(cancel: i32, event: PollFd) needs { Interrupt, Alsa } fails { Error } {",
         "fn check_stream("+timer+"cancel: i32, event: PollFd) needs { Interrupt, Alsa, std.sys.Clock } "
         "fails { Error } {\n    dry_current(permit)?", 1),
        ("check_stream(fds[0].fd,", "check_stream(permit, fds[0].fd,", 8),
        ("check_stream(cancel, event)?", "check_stream(permit, cancel, event)?", 4),
    ):
        if code.count(old) != sites:
            raise ValueError(f"review dry consent site {old}")
        code = code.replace(old, new)
    return code + "\n" + Path(__file__).with_name("consent.blood.in").read_text()


def guarded(code):
    """Check the still-current permit and stream guards between file chunks."""
    code = fresh(code)
    source = Path("src/samples.blood").read_text()
    start, end = "priv fn program_file(", "priv fn material_frames("
    if source.count(start) != 1 or source.count(end) != 1:
        raise ValueError("review reader boundaries")
    # Keep the production reader's byte, sign, identity and close checks
    # in the temporary copy. Only the post-configuration call uses it.
    reader = start + source.partition(start)[2].partition(end)[0]
    for old, new in (
        (start, "priv fn recheck_file(permit: Option<std.time.Timer>, event: PollFd, "),
        ("std.sys.Fs, Interrupt", "std.sys.Fs, Interrupt, Alsa, std.sys.Clock"),
        ("if cancel is .Some(fd) { check_cancel(fd)? }",
         "if cancel is .Some(fd) { check_stream(permit, fd, event)? }"),
    ):
        if reader.count(old) != 1:
            raise ValueError("review guarded reader")
        reader = reader.replace(old, new)
    for old, new in (
        ("let _ = program_file(source.path,", "let _ = recheck_file(permit, event, source.path,"),
        ("                verify_dry_graph(binding, source, plan)?",
         "                check_stream(permit, cancel, event)?\n                verify_dry_graph(binding, source, plan)?"),
    ):
        if code.count(old) != 1:
            raise ValueError("review configured source and graph checks")
        code = code.replace(old, new)
    return code+"\n"+reader


def retry_audio(code):
    """Retain both ordinary review reads. Change only configured rechecks."""
    code = guarded(code)
    # Reuse the exact stat, descriptor, parse, layout and byte comparisons.
    # A guard failure during a plan retry must not become a stale-file error.
    graph = prefix("authority", "priv fn dry_layout(")
    graph = graph[graph.index("priv fn read_dry_graph("):]
    for old, new in (
        ("read_dry_graph(source: Program", "read_bound_graph(guard: ReadGuard, source: Program"),
        ("verify_dry_graph(binding:", "recheck_graph(guard: ReadGuard, binding:"),
        ("read_dry_graph(source, plan) catch", "read_bound_graph(guard, source, plan) catch"),
        ("std.sys.Fs.read_exact_at(file, 0, st.len)?", "guarded_bytes(file, 0, st.len, guard)?"),
        ("-> DryBinding needs { std.sys.Fs } fails { Error }",
         "-> DryBinding needs { std.sys.Fs, Alsa, Interrupt, std.sys.Clock, std.os.Libc } fails { Error, ReadStop }"),
        ("    needs { std.sys.Fs } fails { Error }",
         "    needs { std.sys.Fs, Alsa, Interrupt, std.sys.Clock, std.os.Libc } fails { Error }"),
        ('Error { .. } => fail Error { message: "stale fixture plan" }',
         'ReadStop { message } => fail Error { message },\n'
         '        Error { .. } => fail Error { message: "stale fixture plan" }'),
    ):
        if graph.count(old) != 1:
            raise ValueError("review configured plan reader")
        graph = graph.replace(old, new)
    for old, new in (
        ("let _ = recheck_file(permit, event, source.path, source.source_format, source.frames, source, .Some(cancel)) catch {",
         "let guard = ReadGuard { permit, cancel, event }\n"
         "                let _ = recheck_file(guard, source.path, source.source_format, source.frames, source) catch {\n"
         "                    ReadStop { message } => fail Error { message },"),
        ("                verify_dry_graph(binding, source, plan)?",
         "                recheck_graph(guard, binding, source, plan)?"),
        ("priv fn recheck_file(permit: Option<std.time.Timer>, event: PollFd, ",
         "priv fn recheck_file(guard: ReadGuard, "),
        ("prior: Program, cancel: Option<i32>)", "prior: Program)"),
        ("-> Program needs { std.sys.Fs, Interrupt, Alsa, std.sys.Clock } fails { Error }",
         "-> Program needs { std.sys.Fs, Interrupt, Alsa, std.sys.Clock, std.os.Libc } fails { Error, ReadStop }"),
        ("if cancel is .Some(fd) { check_stream(permit, fd, event)? }",
         "check_stream(guard.permit, guard.cancel, guard.event)?"),
        ("std.sys.Fs.read_exact_at(file, offset * stride, count * stride)?",
         "guarded_bytes(file, offset * stride, count * stride, guard)?"),
    ):
        if code.count(old) != 1:
            raise ValueError("review configured source reader")
        code = code.replace(old, new)
    # guarded_transfer, run_streams and bound_streams share this service set.
    services = "Alsa, Mixer, Writer, Pcm, Receiver, Interrupt, std.sys.Fs, std.sys.Clock }"
    if code.count(services) != 3:
        raise ValueError("review stream capabilities")
    code = code.replace(services, "std.os.Libc, "+services)
    return code+"\n"+graph+"\n"+Path(__file__).with_name("interruptible.blood.in").read_text()


def stream_caller(code):
    """Declare the common run_streams capability on the remaining caller."""
    services = "needs { Alsa, Mixer, Writer, Pcm, Receiver, Interrupt, std.sys.Stdio"
    if code.count(services) != 1:
        raise ValueError("review optical caller capabilities")
    return code.replace(services, services+", std.os.Libc")


interruptible = {"audio": retry_audio, "optical": stream_caller}
