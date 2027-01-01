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
