"""ANSWER_AND_REASK and STOP nodes (spec 013 T041): the person talks or stops while the bot waits for an answer.

`answer_and_reask` answers what the message asks (the general answer) and shows the open questions again, without
counting an attempt; `stop` closes the open question and says so — the case stays, the next message continues it.
A provider failure of the general answer is retried by the graph before anything is saved."""

from __future__ import annotations

from automind.chat.dialog.contract import Retry, node
from automind.chat.dialog.nodes.confirm import questions_reply
from automind.chat.dialog.nodes.confirm_io import AskIn, AskOut
from automind.chat.dialog.nodes.report import general_text
from automind.chat.dialog.nodes.report_io import GeneralIn, ReplyOut
from automind.chat.dialog.phrases import t
from automind.chat.dialog.turn.context import TurnContext
from automind.shared.messages import say


@node("answer_and_reask", reads=AskIn, writes=AskOut, retry=Retry.PROVIDER)
async def answer_and_reask_node(inp: AskIn, c: TurnContext) -> AskOut:
    """The general answer to the message, then the policy's questions again (G9: always)."""
    answer = await general_text(c, inp.user_text or "", inp.language)
    questions, blocks = await questions_reply(inp, c, again=True)
    await c.status("done", say("status.done", inp.language))
    text = "\n\n".join(x for x in (answer, t("ask_again", inp.language), questions) if x)
    return AskOut(reply_text=text, blocks=blocks, action="ANSWER_AND_REASK")


@node("stop", reads=GeneralIn, writes=ReplyOut)
async def stop_node(inp: GeneralIn, c: TurnContext) -> ReplyOut:
    """The open question closed (nothing else of the case changes) and the stop said in the person's language."""
    case = await c.case()
    if case.pending is not None:
        case.pending = None
        await c.save_case(case, ["stopped by the person: the open question closed"])
    await c.status("done", say("status.done", inp.language))
    return ReplyOut(reply_text=t("stopped", inp.language), blocks=[], action="STOP")
