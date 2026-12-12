# Piazza Development Log

## 2026-11-07

Today I mostly experimented with and decided upon the linters that I'm going to
use for Piazza.  But also this commit bootstraps the genesis structure of the
Piazza application.

Good luck evvybody! &%D

### AI

Installed Claude.


## 2026-11-10

Landed user-registration and JWT-based auth, the implementation of which was
largely lifted from Week 4's Auth API
[cf. https://github.com/se93jmh0/BBK-AdvancedCloudComputing--week4-auth-api].

One notable difference is that I had to adopt SQLAlchemy 2.1, else
`pyrefly check` complained:

    ERROR Argument `Column[str]` is not assignable to parameter `hashed_password` with type `str` in function `security.verify_password` [bad-argument-type]

### AI

Not used.


## 2026-11-13

Added simple smoketest.

### AI

Not used.


## 2026-11-14

Initial work on supporting discussion posts.  We can now create them, although
there's no support for topics, status, comments, or likes/dislikes.

One thing I'm not entirely happy about is that I'm manually having to restore
timezones at the SQLAlchemy model layer after doing a refresh.  Feels clumsy,
but using sqlalchemy.types.DateTime(timezone=True) doesn't appear to work with
SQLite.

### AI

Not used.


## 2026-11-15

Added support for topics in discussion posts.

Notable stuffs:
 * I've had to employ `# pyrefly: ignore` in a few places.  It's not currently
   clear to me if I'm doing something silly, but the code works, so it can't be
   that silly.  But it'd be good if I could figure out something better, or
   otherwise confirm that it's a bug.
 * I'm now seeing more instances of the following when running the unit tests:

       ResourceWarning: unclosed database in <sqlite3.Connection object at ...>

   I'm ignoring it for now, but I'd definitely like to eliminate them at some
   point.

### AI

Encountered Gemini (or whatever it is that serves the _AI Overview_ on
google.com) while searching for the reason that my attempted capture of
already_injected in test_init_encounters_SQLAlchemyError wasn't working.


## 2026-11-16

Added support for adding comments to discussion posts.

The addition of associated unit tests such as test_add_discussion_post_comment
uncovered a bit of a bug that took me while to track down:

    E               fastapi.exceptions.ResponseValidationError: 1 validation error:
    E                 {'type': 'missing', 'loc': ('response', 'topics'), 'msg': 'Field required', 'input': <modules.discussions.models.DiscussionPost object at 0x7dbcd20e4910>}
    E
    E                 File "/home/jhorns01/Uni/BBK/DataAnalyticsAndAI/AdvancedCloudComputing/piazza/modules/discussions/routes.py", line 19, in create_discussion_post
    E                   POST /posts

Eventually I figured out that this was due to the TopicsRegistry singleton
being initialized for every test, but not reset, so it was only populating the
discussion_topics table for the first test's test database.  Oops.

Part of the reason that this took me so long to track down was due to the fact
that the foreign key constraints weren't firing, which would have made the
problem clearer.  Hence the introduction of `pragma foreign_keys=on`.

Other notable stuffs:
 * Noticed that the existing models' columns with foreign key constraints were
   nullable.  Terribad.
 * Added missing types for a couple of the relationship-based model members.

### AI

Not used.


## 2026-11-17

Added support for being able to react to (i.e., like or dislike) discussion
posts.

### AI

Not used.


## 2026-11-21

Added support for getting an individual discussion post, and plumbed in comments
and likes and dislikes.

One thing I'm not entirely happy about is that get_discussion_post takes a
current_user parameter to enforce bearer authentication, but it's not actually
used in the function body.  I wonder if there's a better way...

### AI

Not used.


## 2026-11-22

Added preliminary support for being able to query discussion posts.

Still need to add the ability to filter by topic and/or status.

### AI

Not used.


## 2026-11-24

Added the ability to filter discussion posts by topic.

The slightly tricky bit here was to do with how I'd modelled a
`DiscussionPost`'s topics in SQLAlchemy for validation by Pydantic.  To make
things easy I'd named the topic names as a computed attribute called `topics`,
whereas the associated `DiscussionPostTopic` objects were stored as `__topics`.
Since a prefix of `__` means that the attribute is private, it was not possible
to reference the relationship I needed for the first join in
`get_discussion_posts`.  My solution was to accept the fact that I was clearly
partly designing SQLAlchemy models for Pydantic, and thus rename the attributes
in SQLAlchemy's `DiscussionPost`, and use a `validation_alias` in Pydantic's
`DiscussionPost` to point it at the flattened list of topic names.

### AI

Not used.


## 2026-11-29

Added support for a discussion post having an explicit status (Live or Expired),
and modified the `/posts` endpoint to enable querying by said status.

Two fun things here:
 * Introduced a new dependency injection point in the form of
   `get_current_time` for unit-testing purposes.
 * Utilized Pydantic's validation context mechanism to communicate the current
   time alongside the SQLAlchemy model object.

### AI

Not used.


## 2026-11-30

Added support for getting the most-active live post in a topic.

### AI

Not used.


## 2026-12-01

Added /health endpoint.

### AI

Not used.


## 2026-12-08

Added scenario tests.

Notables:
 * I found a wonderful bug due to not being in UTC.  Needed to be using
   `datetime.replace` rather than `datetime.astimezone`.
 * Added the code to check if reacting to posts as the post's author.
 * Added the code to check if reacting to expired posts.

### AI

Not used.


## 2026-12-10

Finally made all the auth-related stuffs a "module", which I had been planning
to do even since I started implementing support for discussion posts.  The hope
is that this slightly improves the architecture of Piazza by grouping code
vertically, rather than horizontally.

This also made it clear to me that get_current_time wasn't really specific to
the discussions module, so I moved it to the top level.

There was very little to this other than adjusting imports, but one thing I did
run into was this:

    import file mismatch:
    imported module 'test_routes' has this __file__ attribute:
      /home/jhorns01/Uni/BBK/DataAnalyticsAndAI/AdvancedCloudComputing/piazza/modules/auth/tests/test_routes.py
    which is not the same as the test file we want to collect:
      /home/jhorns01/Uni/BBK/DataAnalyticsAndAI/AdvancedCloudComputing/piazza/modules/discussions/tests/test_routes.py
    HINT: remove __pycache__ / .pyc files and/or use a unique basename for your test file modules

This necessitated adding __init__.py files, but as a result of playing around
with those a little, I also figured out how to do intra-module relative imports
in the tests (as opposed to having to include the name of the module, which I
considered non-ideal).

### AI

Not used.


## 2026-12-11

Refactored `test_routes.py`.

### AI

Asked Claude Opus 5.5 how to get datetime to output "Z"s rather than offsets.
D'Oh!
