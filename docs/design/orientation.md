# Orientation: why and how it reaches sessions

Non-normative. The rules are SPEC §9.3 and §9.5.

## Why there is an orientation

Claude sessions in a product repository (workers, the lead, the operator's interactive sessions)
otherwise learn about the plane only from each prompt. Nothing gives them a standing picture of the
system, the seats or their authority. The orientation is that picture, kept short and role-neutral;
role-specific authority stays in each role's own instructions.

## The earlier mechanism: managed copies

Before the plugin, products held managed copies of the orientation and the protocols; the plugin's
SessionStart hook and skills replaced them.

## How the orientation was accepted

A product held the orientation and the import, a fresh headless session asked "what is your delivery
role and who do you take spec questions to?" answered consistently with it, and a one-line template
edit made the drift check fail. With the plugin, the same question is answered from the SessionStart
context.
