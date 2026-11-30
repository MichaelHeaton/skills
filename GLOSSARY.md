# Glossary

This glossary gives people and agents one consistent meaning for each word, within the scope of this work. It doesn't change dictionary or industry definitions. Each entry starts from a standard definition and narrows it, so that we all use the same word for the same thing. How entries are written: [docs/glossary-format.md](docs/glossary-format.md).

This is the master glossary. Other repos may hold the subset of terms they use.

## Terms

**Service**: a mechanism to enable access to one or more capabilities, where the access is provided using a prescribed interface.
- Source: OASIS Reference Model for Service Oriented Architecture 1.0
- Scope note: running software that does one job, reached by API, web page or port. It has one owner and is started, stopped and monitored as one unit. In Nexus, a service also owns its own data.
- Related, not the same: **software** (what it runs), **instance** (one running copy), **application**, **feature** (what a person uses, built from services)

**Software**: computer programs, procedures, and possibly associated documentation and data pertaining to the operation of a computer system.
- Source: ISO/IEC/IEEE 24765, Systems and software engineering — Vocabulary
- Scope note: the programs and files themselves, as source code, a build or an installed copy, whether or not they're running. When software runs, that copy is a service or an instance.
- Related, not the same: **service**, **instance**, **application**, **platform**

**Platform**: the type of computer or hardware device and/or associated operating system, or a virtual environment, on which software can be installed or run.
- Source: ISO/IEC/IEEE 24765, Systems and software engineering — Vocabulary
- Scope note: what other software is built on or runs on. Two kinds in this work. An infrastructure platform is everything other software is built, delivered and run on: hardware and hypervisors (the homelab), cloud accounts (the AWS Organization), and the delivery tooling (the GitHub organization and CI/CD pipelines). A software platform is a set of services that features are built from (Nexus).
- Related, not the same: **stack**, **service**, **software**, **instance**

**Infrastructure as code (IaC)**: managing and provisioning infrastructure through machine-readable definition files, rather than manual setup or interactive tools.
- Source: Kief Morris, Infrastructure as Code (O'Reilly)
- Scope note: changes go through CI/CD, with a plan before apply. For each product, use its best-supported way to be managed (its native API, Terraform or OpenTofu when the provider covers what's needed, Ansible, PowerShell), with the fewest tools that do the job.
- Related, not the same: **platform**, **platform-bootstrap**

**platform-bootstrap**: the repo in an organization that manages that organization's infrastructure platform as infrastructure as code.
- Source: own naming convention (no industry standard)
- Scope note: one per organization. The organization that owns the repo says whose platform it is, so the name never says "homelab". It covers cloud accounts, the SaaS services the organization uses, the GitHub organization and its pipelines.
- Related, not the same: **platform**, **infrastructure as code**

**Stack**: a collection of resources that you can manage as a single unit.
- Source: AWS CloudFormation User Guide
- Scope note: one deployable unit, created, updated and deleted together. In infrastructure: a CloudFormation stack, or one Terraform or OpenTofu root (`terraform/<stack>/`). In containers: a Docker Compose stack (Portainer, Swarm), or a set of Kubernetes manifests deployed together (a Helm release or an Argo CD Application).
- Related, not the same: **technology stack**, **service** (a stack can run several), **platform**, **infrastructure as code**

**Instance**: a single occurrence of an entity.
- Source: ISO/IEC/IEEE 24765, Systems and software engineering — Vocabulary
- Sense 1 (infrastructure): one running copy of something: a VM (an EC2 instance), a container, or a running copy of software. Several instances can run side by side, for example in a cluster or behind a load balancer.
- Sense 2 (product): a named, often branded, deployment of a product for one organization, with its own environments, configuration and data. Source: common SaaS usage (ServiceNow, GitLab, Mastodon instances). Iris is the household's Nexus instance.
- Scope note: in sense 2, always name the product ("a Nexus instance", "the Iris instance") so it never reads as sense 1.
- Related, not the same: **service**, **software**, **environment**, **tenant** (one instance can hold several tenants)

**Application**: software designed to help users perform particular tasks or handle particular types of problems, as distinct from software that controls the computer itself.
- Source: ISO/IEC/IEEE 24765, Systems and software engineering — Vocabulary ("application software")
- Scope note: software a person uses directly, through a web page, a phone or a desktop. Plex and Grafana are applications. An application can run as one service or several.
- Also known as: app
- Related, not the same: **service** (what an application runs as), **feature** (a job a person does inside it), **software**, Argo CD Application (a Kubernetes deploy unit; see **stack**)

**Feature**: a distinguishing characteristic of a software item, such as its functionality, performance or portability.
- Source: ISO/IEC/IEEE 24765, Systems and software engineering — Vocabulary
- Scope note: something a person uses to get a job done, built from services. A feature never owns data directly; anything it keeps lives in one of its services, so every new feature names the service that holds its data, or a new service is created for it. The family council is a feature built from Wiki plus Voting.
- Related, not the same: **service**, **application**, **widget**

**Technology stack**: the set of technologies (languages, frameworks, databases, runtimes) that an application or service is built and run with.
- Source: common industry usage (no formal standard)
- Scope note: always written in full, never as "stack" alone, which means a deployable unit. Example: the LGTM technology stack is Loki, Grafana, Tempo and Mimir.
- Also known as: tech stack
- Related, not the same: **stack**, **platform**, Grafana Cloud stack (Grafana Cloud's name for one hosted copy of its services)

**Nexus**: the software platform this work builds: a set of services that features are built from.
- Source: own name (no industry standard)
- Scope note: services such as Tickets, Wiki, Voting, **NIAM**, and People and Organizations. Each service owns its own data, and features combine them; for example, follow-up on an interaction is People and Organizations plus Tickets. It's the default product for new work.
- Related, not the same: **platform**, **service**, **feature**

**Identity and access management (IAM)**: the discipline that lets the right people or machines access the right resources at the right time for the right reasons.
- Source: Gartner IT Glossary
- Scope note: who someone is (accounts, sign-in) and what they may reach (groups, policies, permission levels).
- Related, not the same: **NIAM**

**NIAM**: the Nexus service for identity and access management.
- Source: own name (no industry standard)
- Scope note: holds accounts, groups, policies and permission levels. Access comes only from groups, policies and permission levels; no person is a special type, so "child" or "adult" is never a role.
- Formerly: Quartermaster
- Related, not the same: **IAM**, **tenant**, **space**

**Gateway**: a single entry point in front of a set of services that receives each request, checks who is asking, applies policy and routes the request to the right service.
- Source: NIST SP 800-204, Security Strategies for Microservices-based Application Systems ("API gateway")
- Scope note: two kinds in this work. An API gateway, for applications calling services. An agent gateway, for agents calling tools over **MCP**; the software it runs is agentgateway. Either way, the gateway checks access against **NIAM** and holds no data of its own.
- Related, not the same: **service**, **MCP**, **NIAM**, load balancer (routes traffic but doesn't check who is asking)

**Model Context Protocol (MCP)**: an open protocol that enables seamless integration between LLM applications and external data sources and tools.
- Source: Model Context Protocol specification (modelcontextprotocol.io)
- Scope note: an MCP server offers tools (for example, the Tickets tools); an MCP client is the agent's side that calls them. In this work, agents reach MCP servers through the agent gateway, not directly.
- Related, not the same: **gateway**, **service** (an MCP server is usually a thin front on a service), API

**Widget**: a self-contained piece of a web page that one service owns and ships, and that can be placed on any page, portal or dashboard that hosts it.
- Source: built on "Micro Frontends" (Cam Jackson, martinfowler.com, 2019)
- Scope note: a widget gets its data only from its own service, so moving it between pages changes nothing about where the data lives.
- Related, not the same: **feature**, **service**, panel (Grafana), portlet, web component (a way to build one)

**Module**: a program unit that is discrete and identifiable with respect to compiling, combining with other units, and loading.
- Source: ISO/IEC/IEEE 24765, Systems and software engineering — Vocabulary
- Scope note: any unit of code with an interface and an implementation, at any size: a function, a package, or a Terraform module. A module is code; when it runs, it runs inside a service.
- Related, not the same: **service**, **software**, **widget**, component

**Tenant**: a group of users who share common access, with specific privileges, to one running copy of software.
- Source: common SaaS usage (Gartner IT Glossary, "multitenancy")
- Scope note: in Nexus, the top-level organizational unit. A tenant holds **spaces**, and one tenant's data is never visible to another tenant.
- Formerly: realm
- Related, not the same: **space**, **NIAM**, Microsoft Entra tenant (Microsoft's directory for one organization)

**Space**: a named area inside a tenant that groups content and is a security boundary.
- Source: common collaboration-tool usage (Atlassian Confluence "space"); the boundary idea follows NIST's "authorization boundary"
- Scope note: a person can reach some spaces and not others. Inside a space they can reach, their level of access comes from the groups they're in and the policies applied to them in **NIAM**. Spaces can nest.
- Related, not the same: **tenant** (holds spaces), **NIAM**, Slack or Notion workspace

**Environment**: a subset of the IT infrastructure that is used for a particular purpose, for example a live environment or a test environment.
- Source: ITIL glossary
- Scope note: one stage that the same software moves through: dev, test, stage, prod. Each environment has its own configuration and data, and never shares data with another.
- Related, not the same: **instance** (what runs inside an environment), **stack**, GitHub Environment (a deployment gate in GitHub Actions), Claude Code cloud environment (the setup a cloud session runs in)

**Site**: a physical location where infrastructure runs, with its own network and power.
- Source: common data-center and networking usage (no single standard)
- Scope note: the house and the RV are separate sites. Each site has its own network, and some things run at only one of them.
- Related, not the same: **environment** (a stage, not a place), **platform**, Atlassian site (Atlassian's name for one cloud account)
