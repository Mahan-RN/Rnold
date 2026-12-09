<!-- Tech stack badges -->
<p align="center">
  <img width="400px" src="assets/Rnold_logo.jpg" alt="Rnold logo">
</p>
<br/>
<p align="center">
    <a href="https://fastapi.tiangolo.com/">
    <img src="https://img.shields.io/badge/fastapi-109989?style=for-the-badge&logo=FASTAPI&logoColor=white" alt="FastAPI badge">
    </a>
    <a href="https://www.postgresql.org/">
    <img src="https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL badge">
    </a>
    <a href="https://www.docker.com/">
    <img src="https://img.shields.io/badge/Docker-2CA5E0?style=for-the-badge&logo=docker&logoColor=white" alt="Docker badge">
    </a>
    <a href="https://react.dev/">
    <img src="https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB" alt="React badge">
    </a>
    <br/>
    <br/>
    <a href="https://www.python.org/">
    <img src="https://img.shields.io/badge/Python-FFD43B?style=for-the-badge&logo=python&logoColor=blue" alt="Python badge">
    </a>
    <a href="https://www.sqlalchemy.org/">
    <img src="https://img.shields.io/badge/sqlalchemy-%23D71F00.svg?style=for-the-badge&logo=sqlalchemy&logoColor=white" alt="SQLAlchemy badge">
    </a>
    <a href="https://docs.pytest.org/en/stable/">
    <img src="https://img.shields.io/badge/PyTest-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white" alt="Pytest badge">
    </a>
    <a href="https://pydantic.dev/">
    <img src="https://img.shields.io/badge/pydantic-%23E92063.svg?style=for-the-badge&logo=pydantic&logoColor=white" alt="Pydantic badge">
    </a>
    <br/>
    <a href="https://vite.dev/">
    <img src="https://img.shields.io/badge/vite-%23646CFF.svg?style=for-the-badge&logo=vite&logoColor=white" alt="Vite badge">
    </a>
    <a href="https://reactrouter.com/">
    <img src="https://img.shields.io/badge/React_Router-%23CA4245.svg?style=for-the-badge&logo=react-router&logoColor=white" alt="React Router badge">
    </a>
    <a href="https://www.typescriptlang.org/">
    <img src="https://img.shields.io/badge/typescript-%23007ACC.svg?style=for-the-badge&logo=typescript&logoColor=white" alt="TypeScript badge">
    </a>
    <a href="https://render.com/">
    <img src="https://img.shields.io/badge/render-%23000000.svg?style=for-the-badge&logo=render&logoColor=white" alt="Render">
    </a>
    <a href="https://www.cloudflare.com/">
    <img src="https://img.shields.io/badge/Cloudflare-%23F38020.svg?style=for-the-badge&logo=Cloudflare&logoColor=white" alt="Cloudflare">
    </a>
</p>
<br/>

<!-- Repository badges -->
<p align="center">
  <img alt="GitHub Actions Workflow Status" src="https://img.shields.io/github/actions/workflow/status/mahan-rn/rnold/ci.yml?style=flat-square&label=CI">
  <img alt="Codecov" src="https://img.shields.io/codecov/c/github/mahan-rn/rnold?style=flat-square&logo=codecov&color=%23BF40BF">
  <img alt="GitHub License" src="https://img.shields.io/github/license/mahan-rn/rnold?style=flat-square&logo=gnu&link=https%3A%2F%2Fgithub.com%2FMahan-RN%2FRnold%2Fblob%2Fmain%2FLICENSE">
  <img alt="Static Badge" src="https://img.shields.io/badge/code_style-ruff-black?style=flat-square&logo=Ruff&link=https%3A%2F%2Fdocs.astral.sh%2Fruff%2F">
  <img alt="Static Badge" src="https://img.shields.io/badge/python-3.13-blue?style=flat-square&logo=python&link=https%3A%2F%2Fwww.python.org%2F">
  <img alt="Static Badge" src="https://img.shields.io/badge/PRs-welcome-gold?style=flat-square">

</p>

# Rnold 💪

Rnold is a free and open-source online coding platform for learning the [R programming language](https://www.r-project.org/about.html).

**Try it now at [rnold.ca](https://rnold.ca/)**, no setup needed 🚀🚀🚀.

<sub>This `readme` file is NOT AI written! I typed it all by hand, so don't feel bad spending time to read it; I'd appreciate it 🫡</sub>

https://github.com/user-attachments/assets/8bf38f1d-a3ef-4bed-a04b-aaf50cfdb28d

## Table of Contents

* [Motivation](#motivation)
* [Why Rnold?](#why-rnold)
  * [Scope](#scope)
  * [Target Audience](#target-audience)
* [Tech Stack](#tech-stack)
  * [Backend](#backend)
  * [Frontend](#frontend)
  * [Third-party Services](#third-party-services)
* [Architecture](#architecture)
* [Contributing](#contributing)
* [License](#license)
* [Author](#author)

## Motivation

One of the first things that life science students are taught when learning R for the first time is how to load a CSV file, something like `df <- read.csv("your_file.csv")`. Around this time, they are also introduced to some magical words like *vectors* and *objects*.
Then, they are asked to analyze some dataset, often using some *package* (another magical word) like `tidyverse` or `ggplot`. A long time ago, in a degree far, far away*, I was one of those students. From my experience, this heavily outcome-oriented approach leads 
to overreliance on already existing solutions**, limits creativity, and reduces code comprehension. 

These led to Rnold, my first full-stack personal project. Read below to learn how Rnold helps with these issues and empowers learners to write and understand R better.

<sub>*Well, perhaps not that long ago. I finished my honours biology degree in spring 2025 and started CS in fall 2025. And in the last year of my biol degree I took more CS and math courses combined than biology 😈.</sub>

<sub>**For example, copy-pasting code from Stack Overflow in the old days or, more recently, asking AI agents to do everything, without putting much thought into it.</sub>

## Why Rnold?

Whether you are a student interested in learning R or an instructor looking for a modern and accessible resource for your students, Rnold is probably the right resource for you:

- **✅ Beginner Friendly** - No programming background needed. The curriculum is structured and moves incrementally, building on previous topics. 
- **✅ Accessible** - Anyone with an internet connection and a computer can access Rnold.
- **✅ No Setup Needed** - No need to install and set up an IDE (e.g., RStudio or VS Code). No need to spend time finding the right dataset and framing your question.
- **✅ Code Auto-grading** - Get feedback on your solution with a single click.
- **✅ Free and Open-source** - No subscriptions, no paywalls. All the code is open-source, increasing trust.
- **✅ Actively Maintained and Open to Requests** - I plan to maintain this project for the long-term and improve it over time. Suggestions and requests are welcome.  

### Scope

Rnold is focused on helping students build a strong foundation in base R and, through this, to expose them to key computer science ideas that will be applicable to any task and any dataset, in any programming language. 

Although R comes with many powerful packages that are indispensable to many data analysis tasks, at this time Rnold does not try to cover any of them and is solely focused on base R (which ultimately every package relies on). 

### Target Audience

No programming background is needed to use Rnold. You will probably have to Google things, but that's a skill in itself. 

If you are an R pro, try some of the more challenging questions and consider contributing to Rnold by opening a GitHub issue and suggesting additional problems to add.  

## Tech Stack

### Backend
- **[Python](https://www.python.org/)**: core language
- **[FastAPI](https://fastapi.tiangolo.com/)**: web framework for the REST API
- **[SQLAlchemy](https://www.sqlalchemy.org/)**: ORM and database toolkit
- **[PostgreSQL](https://www.postgresql.org/)**: relational database
- **[Alembic](https://alembic.sqlalchemy.org/)**: database migrations
- **[Docker](https://www.docker.com/)**: containerization for deployment

### Frontend
- **[React](https://react.dev/)** + **[TypeScript](https://www.typescriptlang.org/)**: UI library with static typing
- **[Vite](https://vite.dev/)**: dev server and build tool
- **[React Router](https://reactrouter.com/)**: client-side routing
- **[WebR](https://docs.r-wasm.org/webr/latest/)**: client-side R runtime (via WebAssembly) 

### Third-party Services
- **[Render](https://render.com/)**: hosting for the backend, static frontend, and managed PostgreSQL database
- **[Cloudflare](https://www.cloudflare.com/)**: DNS and CDN
- **[Umami](https://umami.is/)**: privacy-focused web analytics
- **[GitHub](https://github.com/)**: OAuth 2.0 provider

## Architecture

A high-level architecture diagram of Rnold showing how the tech stack works together:

<p align="center">
    <img width="800px" src="docs/Rnold_architecture_diagram.drawio.svg" alt="Rnold architecture diagram">
</p>

(This diagram ignores some details for simplicity, like 3rd-party services and Docker containerization)

## Contributing

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for how to set up the project locally and run the app.

## License

This project is licensed under the [GNU General Public License v3.0 (GPL-3.0)](LICENSE).

## Author

**Mahan Rafieenaini**: designed, developed, and maintained by me.

- GitHub: [@Mahan-RN](https://github.com/mahan-rn)
- LinkedIn: [Mahan Rafieenaini](https://www.linkedin.com/in/mahan-rafieenaini)
