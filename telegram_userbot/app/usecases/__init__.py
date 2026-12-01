"""Use case'lar — dasturning "ssenariylari".

Har bir use case bitta ishni bajaradi: xabarga javob kerakmi, javobni
qanday tayyorlash, uni qanday yetkazish. Ular faqat portlarga (interfeys)
tayanadi, shuning uchun Telegram ham, AI ham almashtirilishi mumkin.
"""

from app.usecases.deliver_reply import DeliverReply
from app.usecases.generate_reply import GenerateReply
from app.usecases.should_reply import ReplyPolicy, ShouldReply

__all__ = ["DeliverReply", "GenerateReply", "ReplyPolicy", "ShouldReply"]
