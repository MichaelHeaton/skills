# Glossary

This glossary gives people and agents one consistent meaning for each word, within the scope of this work. It doesn't change dictionary or industry definitions. Each entry starts from a standard definition and narrows it, so that we all use the same word for the same thing. How entries are written: [docs/glossary-format.md](docs/glossary-format.md).

This is the master glossary. Other repos may hold the subset of terms they use.

## Terms

### Agent

Anything that can be viewed as perceiving its environment through sensors and acting upon that environment through actuators.
- Source: Russell and Norvig, Artificial Intelligence: A Modern Approach ("agent")
- Scope note: an AI or automated identity that does work, such as a coding agent or a scheduled job with its own account. Like a [human](#human), it is one kind of [principal](#principal). Access comes from the same groups and policies as a human's, never from being an agent.
- Related, not the same: [human](#human), [principal](#principal) (either one), monitoring or CI agent (a program that collects data or runs jobs, with no identity of its own)

### Application

Software designed to help users perform particular tasks or handle particular types of problems, as distinct from software that controls the computer itself.
- Source: ISO/IEC/IEEE 24765, Systems and software engineering — Vocabulary ("application software")
- Scope note: software a person uses directly, through a web page, a phone or a desktop. Plex and Grafana are applications. An application can run as one service or several.
- Also known as: app
- Related, not the same: [service](#service) (what an application runs as), [feature](#feature) (a job a person does inside it), [software](#software), Argo CD Application (a Kubernetes deploy unit; see [stack](#stack))

### Approved runner

The runner that CI jobs in a repo must run on, where a runner is the machine or service that executes the jobs of a CI workflow.
- Source: GitHub Actions documentation ("runner"); "approved" is own usage (no industry standard)
- Scope note: as of 10 Dec 2026. For every personal repo, private or public (on the MichaelHeaton GitHub account, Colony Protocol included), the approved runner is Woodpecker CI on the k3s cluster, and new or changed jobs go in the repo's `.woodpecker/` directory. The GitHub self-hosted runner (runner-lxc-01 and its sibling runners) is being retired: jobs already on it are temporary, no new job goes on it, and no new sibling runner is registered. A repo owned by a GitHub organization rather than the personal account uses GitHub-hosted runners, so that it is never linked to the homelab. A public personal repo also uses Woodpecker, with Trusted off and approval required for every pull request, so a pull request from a fork never runs its code on the home network until Michael approves it (decided by Michael, 10 Dec 2026). Where a job can't run on Woodpecker yet (for example, one that needs GitHub OIDC), the file that defines the job names the ticket that moves it. Other docs, tests and workflows don't name a runner: they say "the approved runner (see the glossary)" and link to this entry at https://github.com/MichaelHeaton/skills/blob/main/GLOSSARY.md#approved-runner, so when the answer changes, only this entry changes.
- Related, not the same: GitHub-hosted runner (a virtual machine GitHub runs a job on), self-hosted runner (a runner on a machine of our own, for any CI system), Woodpecker agent (the Woodpecker process that picks up and runs jobs)

### Cook time

The time that must pass after a new release is published before an update to it is considered stable enough to apply.
- Source: Renovate documentation, "minimumReleaseAge" (formerly "stabilityDays")
- Scope note: how long a pending update waits before it may run, so other users find the release's bugs first. It starts from a base per bump class (patch, minor, major) and grows with the update's risk rating; the numbers are configuration in the update-risk-evaluation skill, never fixed in text. A long cook time delays an update, it never forbids one.
- Also known as: minimum release age
- Related, not the same: bake time (how long a deployment is watched in one stage before it moves to the next), maintenance window (when an update may run, not how long it waits)

### Deterministic

Behavior that can be completely predicted from the input: the same input always gives the same result.
- Source: NIST Dictionary of Algorithms and Data Structures ("deterministic algorithm")
- Scope note: a check is deterministic when a script, test or hook gives the same pass or fail on every run. Only a deterministic check is a rule; rules live in hooks, tests and CI, not in a skill's text.
- Related, not the same: [non-deterministic](#non-deterministic)

### Domain

A high-level business area that groups the systems sharing its terminology, purpose and documentation.
- Source: Backstage System Model (Spotify), "Domain"
- Scope note: a business area, such as home automation or the Nexus platform. Each [system](#system) belongs to one domain. A domain is a label for grouping and ownership, not something that runs.
- Related, not the same: [system](#system) (what a domain holds), [product](#product), bounded context (domain-driven design), DNS domain name

### Environment

A subset of the IT infrastructure that is used for a particular purpose, for example a live environment or a test environment.
- Source: ITIL glossary
- Scope note: one stage that the same software moves through: dev, test, stage, prod. Each environment has its own configuration and data, and never shares data with another.
- Related, not the same: [instance](#instance) (what runs inside an environment), [stack](#stack), GitHub Environment (a deployment gate in GitHub Actions), Claude Code cloud environment (the setup a cloud session runs in)

### Feature

A distinguishing characteristic of a software item, such as its functionality, performance or portability.
- Source: ISO/IEC/IEEE 24765, Systems and software engineering — Vocabulary
- Scope note: something a person uses to get a job done, built from services. A feature never owns data directly; anything it keeps lives in one of its services, so every new feature names the service that holds its data, or a new service is created for it. The family council is a feature built from Wiki plus Voting.
- Related, not the same: [service](#service), [application](#application), [widget](#widget)

### Gateway

A single entry point in front of a set of services that receives each request, checks who is asking, applies policy and routes the request to the right service.
- Source: NIST SP 800-204, Security Strategies for Microservices-based Application Systems ("API gateway")
- Scope note: two kinds in this work. An API gateway, for applications calling services. An agent gateway, for agents calling tools over [MCP](#model-context-protocol-mcp); the software it runs is agentgateway. Either way, the gateway checks access against [NIAM](#niam) and holds no data of its own.
- Related, not the same: [service](#service), [MCP](#model-context-protocol-mcp), [NIAM](#niam), load balancer (routes traffic but doesn't check who is asking)

### Human

A living person.
- Source: common usage (no industry standard)
- Scope note: a person with an account, as opposed to an [agent](#agent). No person is a special type: access comes only from groups, policies and permission levels, not from age or family role. Work only a person can do, such as a merge or an approval, is a human's.
- Related, not the same: [agent](#agent), [principal](#principal) (either one)

### Identity and access management (IAM)

The discipline that lets the right people or machines access the right resources at the right time for the right reasons.
- Source: Gartner IT Glossary
- Scope note: who someone is (accounts, sign-in) and what they may reach (groups, policies, permission levels).
- Related, not the same: [NIAM](#niam)

### Infrastructure as code (IaC)

Managing and provisioning infrastructure through machine-readable definition files, rather than manual setup or interactive tools.
- Source: Kief Morris, Infrastructure as Code (O'Reilly)
- Scope note: changes go through CI/CD, with a plan before apply. For each product, use its best-supported way to be managed (its native API, Terraform or OpenTofu when the provider covers what's needed, Ansible, PowerShell), with the fewest tools that do the job.
- Related, not the same: [platform](#platform), [platform-bootstrap](#platform-bootstrap)

### Instance

A single occurrence of an entity.
- Source: ISO/IEC/IEEE 24765, Systems and software engineering — Vocabulary
- Sense 1 (infrastructure): one running copy of something: a VM (an EC2 instance), a container, or a running copy of software. Several instances can run side by side, for example in a cluster or behind a load balancer.
- Sense 2 (product): a named, often branded, deployment of a product for one organization, with its own environments, configuration and data. Source: common SaaS usage (ServiceNow, GitLab, Mastodon instances). Iris is the household's Nexus instance.
- Scope note: in sense 2, always name the product ("a Nexus instance", "the Iris instance") so it never reads as sense 1.
- Related, not the same: [service](#service), [software](#software), [environment](#environment), [tenant](#tenant) (one instance can hold several tenants)

### Model Context Protocol (MCP)

An open protocol that enables seamless integration between LLM applications and external data sources and tools.
- Source: Model Context Protocol specification (modelcontextprotocol.io)
- Scope note: an MCP server offers tools (for example, the Tickets tools); an MCP client is the agent's side that calls them. In this work, agents reach MCP servers through the agent gateway, not directly.
- Related, not the same: [gateway](#gateway), [service](#service) (an MCP server is usually a thin front on a service), API

### Module

A program unit that is discrete and identifiable with respect to compiling, combining with other units, and loading.
- Source: ISO/IEC/IEEE 24765, Systems and software engineering — Vocabulary
- Scope note: any unit of code with an interface and an implementation, at any size: a function, a package, or a Terraform module. A module is code; when it runs, it runs inside a service.
- Related, not the same: [service](#service), [software](#software), [widget](#widget), component

### Nexus

The software platform this work builds: a set of services that features are built from.
- Source: own name (no industry standard)
- Scope note: services such as Tickets, Wiki, Voting, [NIAM](#niam), and People and Organizations. Each service owns its own data, and features combine them; for example, follow-up on an interaction is People and Organizations plus Tickets. It's the default product for new work.
- Related, not the same: [platform](#platform), [service](#service), [feature](#feature)

### NIAM

The Nexus service for identity and access management.
- Source: own name (no industry standard)
- Scope note: holds accounts, groups, policies and permission levels. Access comes only from groups, policies and permission levels; no person is a special type, so "child" or "adult" is never a role.
- Related, not the same: [IAM](#identity-and-access-management-iam), [tenant](#tenant), [space](#space)
- Formerly: Quartermaster

### Non-deterministic

Behavior that can differ from run to run, even with the same input.
- Source: common computing usage, the opposite of deterministic (no single standard)
- Scope note: an agent following a skill is non-deterministic, because the same prompt can lead to different actions. That's why skills hold goals and guidance, and anything that must happen every time becomes a deterministic check.
- Also known as: nondeterministic
- Related, not the same: [deterministic](#deterministic), nondeterministic algorithm (a theory term: a machine that can take several paths at once)

### Platform

The type of computer or hardware device and/or associated operating system, or a virtual environment, on which software can be installed or run.
- Source: ISO/IEC/IEEE 24765, Systems and software engineering — Vocabulary
- Scope note: what other software is built on or runs on. Two kinds in this work. An infrastructure platform is everything other software is built, delivered and run on: hardware and hypervisors (the homelab), cloud accounts (the AWS Organization), and the delivery tooling (the GitHub organization and CI/CD pipelines). A software platform is a set of services that features are built from (Nexus).
- Related, not the same: [stack](#stack), [service](#service), [software](#software), [instance](#instance)

### platform-bootstrap

The repo in an organization that manages that organization's infrastructure platform as infrastructure as code.
- Source: own naming convention (no industry standard)
- Scope note: one per organization. The organization that owns the repo says whose platform it is, so the name never says "homelab". It covers cloud accounts, the SaaS services the organization uses, the GitHub organization and its pipelines.
- Related, not the same: [platform](#platform), [infrastructure as code](#infrastructure-as-code-iac)

### Principal

A human user or workload that can make a request for an action or operation on a resource.
- Source: AWS Identity and Access Management User Guide
- Scope note: either a [human](#human) or an [agent](#agent); every account is exactly one of the two. Used in APIs and access policies wherever a rule or query applies to both alike, such as asking what a principal can work on next. Checked by [NIAM](#niam).
- Related, not the same: [human](#human), [agent](#agent), [IAM](#identity-and-access-management-iam), role (what a principal holds, not who it is)

### Product

An artifact that is produced, is quantifiable, and can be either an end item in itself or a component item.
- Source: ISO/IEC/IEEE 24765, Systems and software engineering — Vocabulary
- Scope note: one [service](#service) or [application](#application) listed in the service catalog, with an owner. Each product belongs to a [system](#system), and each system to a [domain](#domain).
- Also known as: component (Backstage)
- Related, not the same: [service](#service), [application](#application), [system](#system), [feature](#feature)

### Runbook

A predetermined set of procedures to achieve a specific outcome.
- Source: AWS Well-Architected Framework, Operational Excellence pillar
- Sense 1 (written): step-by-step instructions a person follows for one task, with how to check it worked and how to undo it.
- Sense 2 (automated): the same steps as a job a system runs. Source: AWS Systems Manager Automation and Azure Automation runbooks.
- Scope note: a written runbook is the first draft of the automation. Once the steps work by hand, they move into a deterministic tool (an Ansible playbook, a script or an automated runbook), and the written runbook keeps when to use it, how to verify it and how to undo it.
- Related, not the same: [deterministic](#deterministic), Ansible playbook (a file Ansible runs to configure systems), incident-response playbook (a guide for investigating a problem, not fixed steps)

### Service

A mechanism to enable access to one or more capabilities, where the access is provided using a prescribed interface.
- Source: OASIS Reference Model for Service Oriented Architecture 1.0
- Scope note: running software that does one job, reached by API, web page or port. It has one owner and is started, stopped and monitored as one unit. In Nexus, a service also owns its own data.
- Related, not the same: [software](#software) (what it runs), [instance](#instance) (one running copy), [application](#application), [feature](#feature) (what a person uses, built from services)

### Site

A physical location where infrastructure runs, with its own network and power.
- Source: common data-center and networking usage (no single standard)
- Scope note: the house and the RV are separate sites. Each site has its own network, and some things run at only one of them.
- Related, not the same: [environment](#environment) (a stage, not a place), [platform](#platform), Atlassian site (Atlassian's name for one cloud account)

### Software

Computer programs, procedures, and possibly associated documentation and data pertaining to the operation of a computer system.
- Source: ISO/IEC/IEEE 24765, Systems and software engineering — Vocabulary
- Scope note: the programs and files themselves, as source code, a build or an installed copy, whether or not they're running. When software runs, that copy is a service or an instance.
- Related, not the same: [service](#service), [instance](#instance), [application](#application), [platform](#platform)

### Space

A named area inside a tenant that groups content and is a security boundary.
- Source: common collaboration-tool usage (Atlassian Confluence "space"); the boundary idea follows NIST's "authorization boundary"
- Scope note: a person can reach some spaces and not others. Inside a space they can reach, their level of access comes from the groups they're in and the policies applied to them in [NIAM](#niam). Spaces can nest.
- Related, not the same: [tenant](#tenant) (holds spaces), [NIAM](#niam), Slack or Notion workspace

### Stack

A collection of resources that you can manage as a single unit.
- Source: AWS CloudFormation User Guide
- Scope note: one deployable unit, created, updated and deleted together. In infrastructure: a CloudFormation stack, or one Terraform or OpenTofu root (`terraform/<stack>/`). In containers: a Docker Compose stack (Portainer, Swarm), or a set of Kubernetes manifests deployed together (a Helm release or an Argo CD Application).
- Related, not the same: [technology stack](#technology-stack), [service](#service) (a stack can run several), [platform](#platform), [infrastructure as code](#infrastructure-as-code-iac)

### System

A collection of resources and components that work together, exposing or consuming one or more APIs.
- Source: Backstage System Model (Spotify), "System"
- Scope note: a set of catalog products that work together (see [product](#product)). Whether two systems are independent, and so can be changed in parallel, is worked out from the dependency links between their products, never kept as a hand-made list.
- Related, not the same: [domain](#domain) (holds systems), [product](#product), [platform](#platform), [stack](#stack) (a deployable unit), operating system

### Systems manifest

A file that lists which items a deployment installs on which systems.
- Source: common industry usage (no formal standard)
- Scope note: `manifests/systems.json` in this repo: each skill id mapped to the systems it installs on (`personal`, `work`), with one row for every skill in `skills/`. System here means a class of machine, not the catalog sense above. It decides only which machines get a skill, not what a consumer may load.
- Related, not the same: [system](#system) (a set of catalog products, not a class of machine)

### Technology stack

The set of technologies (languages, frameworks, databases, runtimes) that an application or service is built and run with.
- Source: common industry usage (no formal standard)
- Scope note: always written in full, never as "stack" alone, which means a deployable unit. Example: the LGTM technology stack is Loki, Grafana, Tempo and Mimir.
- Also known as: tech stack
- Related, not the same: [stack](#stack), [platform](#platform), Grafana Cloud stack (Grafana Cloud's name for one hosted copy of its services)

### Tenant

A group of users who share common access, with specific privileges, to one running copy of software.
- Source: Wikipedia, "Multitenancy"
- Scope note: in Nexus, the top-level organizational unit. A tenant holds spaces (see [space](#space)), and one tenant's data is never visible to another tenant.
- Related, not the same: [space](#space), [NIAM](#niam), Microsoft Entra tenant (Microsoft's directory for one organization)
- Formerly: realm

### Widget

A self-contained piece of a web page that one service owns and ships, and that can be placed on any page, portal or dashboard that hosts it.
- Source: built on "Micro Frontends" (Cam Jackson, martinfowler.com, 2019)
- Scope note: a widget gets its data only from its own service, so moving it between pages changes nothing about where the data lives.
- Related, not the same: [feature](#feature), [service](#service), panel (Grafana), portlet, web component (a way to build one)
