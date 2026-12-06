---
name: guard
description: Restrains over-engineering. Use whenever writing or changing code in any language, before the first edit, to keep the change to the simplest design that meets the request.
---

# Over-engineering guard

Write the simplest code that meets the request as stated now. An explicit user
request or a documented repo convention wins over any rule below.

Through the whole task:

1. No new interface, abstract type or injection seam unless (a) two
   implementations exist in this change or already in the repo, or (b) it wraps
   something external or non-deterministic (clock, randomness, network, file
   system, another service) and the repo's tests already substitute such
   things. "For testability" alone is not a reason. Where a seam is justified,
   prefer a function parameter or the platform's own type to a new interface.
2. No factory, strategy, builder, wrapper, plugin point, config option, generic
   parameter or optional argument for a need nobody stated. No handling for
   cases that cannot occur.
3. Do it the way the nearest similar code in this repo does it. Never add a
   second way to do something the repo already does. New dependency: only if
   the standard library and existing dependencies cannot do it; say why.
4. Change only what the task needs. Mention other improvements; do not make
   them.
5. Before you finish, reread your diff. Delete unused code, inline any
   wrapper, helper or type used once that only forwards a call or renames
   something, and remove any new file the change works without.

End with a short report. First, in one or two lines: new files, new types, new
dependencies, and the reason for each new abstraction or dependency. If there
are none, say "none". Then list, in one line each, the cases you chose not to
handle and any assumption you made where the request was open (for example
"names are compared case-sensitively"). The user decides whether they are
needed.
