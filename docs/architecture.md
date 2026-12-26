# Architecture

From the outside to the inside, in the levels of the [C4 model](https://c4model.com). A change that makes one of these
diagrams wrong also changes the diagram, in the same pull request.

Any project can use it. [EdgeSimPy.WEB](https://github.com/ArielMAJ/EdgeSimPy.WEB.Sys/blob/main/docs/architecture.md) is one of them.

## 1. Context

```mermaid
flowchart LR
    project["Server of a project"] -->|"what is on for this person?"| flags["ARTA.Flags<br/><i>FastAPI, this repository</i>"]
    project -->|"an admin changed this flag"| flags
    backoffice["ARTA.Backoffice"] -->|"the key of who takes care of all"| flags
    flags --> database[("PostgreSQL")]
```

What each flag means, and who can change it, stay in the project. Here a flag is only a name and its rules.

## 2. Components

```mermaid
flowchart TD
    request(["Request"]) --> size["SizeLimitMiddleware"]
    size --> dependencies["dependencies, rate_limits<br/><i>which project has this key</i>"]
    dependencies --> evaluation["entrypoints/evaluation<br/><i>OpenFeature protocol (OFREP)</i>"]
    dependencies --> flag["entrypoints/flag<br/><i>list, change, delete, history</i>"]
    dependencies --> projects["entrypoints/projects<br/><i>register, change keys</i>"] --> projectservice["ProjectService"] --> database
    evaluation --> service["FlagService"]
    flag --> service
    service --> rollout["rollout<br/><i>who a flag is on for</i>"]
    service --> database[("PostgreSQL")]
```

## 3. Who gets a feature

The most specific rule wins.

```mermaid
flowchart TD
    start(["Is it on for this person?"]) --> enabled{"Is the flag on?"}
    enabled -->|no| off["Off"]
    enabled -->|yes| excluded{"Never for this person?"}
    excluded -->|yes| off
    excluded -->|no| everyone{"For everyone?"}
    everyone -->|yes| on["On"]
    everyone -->|no| chosen{"One of the chosen people?"}
    chosen -->|yes| on
    chosen -->|no| percentage{"Inside the percentage?"}
    percentage -->|yes| on
    percentage -->|no| off
```

Each person has a fixed place from 0 to 100 in each flag, which comes from a hash. So the answer is always the same, and
raising the percentage only adds people.

## 4. Data

There is one table, `flag_changes`. Each change is a new line, with who did it and when, and the last one of a flag is how
it is now. So the history needs no other table. Deleting a flag deletes all of its lines.

## 5. From a change to production

```mermaid
flowchart LR
    branch["Branch"] -->|"pull request, tests"| dev
    dev -->|"release pull request, tests with the whole system"| main
    main --> vercel["Vercel"]
    main --> tag["Tag and GitHub release"]
```
