# ARTA.Flags

Turns features of any ARTA project on and off, without a new deploy, and remembers who did it and when.

Only the services of a project call it, each project with its own key. What each flag means, its name for people and who can change it stay in the project.

How the parts fit together: [docs/architecture.md](docs/architecture.md).

## Flags

A flag belongs to one project, the one of the key that is used. Its identity is the project and the key together, so `emails` of one project has nothing to do with `emails` of another.

| Request | What it does |
| --- | --- |
| `POST /ofrep/v1/evaluate/flags` | How each flag is **for one person**: `{"context": {"targetingKey": "42"}}` |
| `POST /ofrep/v1/evaluate/flags/{key}` | The same, for one flag |
| `GET /flags` | The rules of each flag |
| `PUT /flags/{key}` | Replaces the rules of a flag, which doesn't have to exist before |
| `DELETE /flags/{key}` | Forgets a flag and its history, so it is off again |
| `GET /flags/{key}/changes` | How it was after each of the last 20 changes, who did it and when |
| `GET /health` | Answers when the service is running |

All but the last need the header `API-KEY`. The first two follow the [OpenFeature Remote Evaluation Protocol](https://openfeature.dev/docs/reference/other-technologies/ofrep/openapi), so the clients of OpenFeature work with this service.

Flags that were never changed aren't in the answers, and **have to be taken as off**. A project should remember the answer for some seconds, and keep using the last one if this service doesn't answer.

## Rollouts

```json
{
  "enabled": true,
  "rollout": "percentage",
  "percentage": 10,
  "users": ["ana@example.com"],
  "excluded_users": ["bia@example.com"],
  "changed_by": "Ada"
}
```

| `rollout` | Who gets it |
| --- | --- |
| `everyone` | Everyone. It is the one used when nothing is said |
| `percentage` | That part of the people, and `users` |
| `users` | Only `users` |

The first of these that applies wins:

1. `enabled: false` turns it off for everyone and keeps the rules, to turn it off in a hurry and on again later.
2. `excluded_users` never get it.
3. `users` always get it.
4. The percentage.

Each person has a fixed place in each flag, from a hash of the project, the flag and the person. So the same person always gets the same answer, raising the percentage only adds people, and different flags begin with different people. Someone without a `targetingKey` is never inside a percentage.

`targetingKey` can be anything that doesn't change for a person, such as a number or an email, as long as the project always uses the same.

A usual way to release something is `users` with the team, then 5, 25 and 50 percent while nothing breaks, and then `everyone`. After that, remove the flag from the code of the project and then delete it here, unless it is there to turn something off in an emergency.

## Projects and security

A project only exists here when someone registered it. Only who takes care of all of them can do it with a request, as said below. In the settings:

1. `make key` makes a random key and its hash.
2. Add `{"id": "my-app", "keys_sha256": ["the hash"]}` to `PROJECTS`, and deploy.
3. Give the key to the server of the project, and to nobody else. It **can't go to a browser or a phone**, as who has it can change the flags.

To change a key, add the hash of the new one next to the old, change it in the project, and remove the old hash.

- The key says which project it is, and there is no other way to say it. So a project can't read or change the flags of another, or know that they exist.
- Only the hashes are here. Who reads the settings can't use them as keys.
- Who tries wrong keys waits after 20 in a minute, and large requests are refused before being read.
- The log has no keys and no users.
- On Vercel there is another door before this one, described below.

## One place for all the projects

`ADMIN_KEYS_SHA256` has the hashes of the keys of who takes care of all the projects, such as ARTA.Backoffice. `make key` makes one too. With one of these keys:

| Request | What it does |
| --- | --- |
| `GET /projects` | All of them, with their keys and how many flags they have |
| `POST /projects` | Registers one, without a deploy: `{"id": "my-app", "by": "Ada"}`. Answers its key, which can't be seen again |
| `POST /projects/{id}/keys` | Another key, to change it without stopping the project |
| `POST /projects/{id}/keys/{key}/revoke` | The next request with it is refused |
| Any of the requests above, with `X-PROJECT: my-app` | The same that the project itself could do |

A project that sends `X-PROJECT` is still itself. The projects in `PROJECTS` work without the database, and their keys there can only be taken away in the settings.

## Run it

```bash
cp .env.example .env
make install up-database migrate run
make test
```

`.env.example` explains the settings. 

## On Vercel

- Everything in `.env.example`, with `DATABASE_ENABLE_CONNECTION_POOLING=false`. Use another database and other keys for previews, **before the first deploy**: each new instance updates its database when it starts.
- Turn **Vercel Authentication** on for all deployments, and give the projects a **Protection Bypass for Automation** secret, which they send in `x-vercel-protection-bypass`.
