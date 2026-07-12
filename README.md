# Deriving KPIs from OCEL in the RoboCup Logistics League

Analytics backend and KPI pipeline for my bachelor's thesis at RWTH Aachen (Knowledge-Based Systems Group and Process and Data Science Group, 2025). This repository contains the object-centric analytics layer that derives Key Performance Indicators from Object-Centric Event Logs (OCEL) for the RoboCup Logistics League (RCLL), together with the API that serves those KPIs to an integrated dashboard.

## Background

Classical manufacturing KPIs, such as those defined in the ISO 22400 standard, assume centralized planning and predefined target times. Autonomous robot systems make their decisions in a decentralized way and in real time, so these metrics cannot be applied directly. This thesis develops a methodology to derive KPIs from Object-Centric Event Logs instead, which can represent interactions between many objects (robots, machines, products, orders) at the same time and are therefore well suited to complex autonomous systems.

## Approach

The data basis was originally 1100 RCLL simulations, of which 562 valid games remained after a quality check. Because the log data contains no planned target times, these were estimated data-driven from the observed execution times, which makes it possible to compute classical efficiency metrics without central planning. On top of the enriched data, KPIs were defined for overall system performance, individual robot efficiency, machine utilization, and order processing and completion, then compared against ISO 22400 and either adopted directly, adapted to autonomous systems, or replaced with new indicators.

## Key findings

The analysis of 562 valid simulation runs shows that classical KPIs alone are not sufficient to evaluate autonomous production systems realistically. The central result is that process reliability, not raw speed, drives performance: a team's success depends far more on a high order completion rate than on fast robot movement, and low utilization of individual machines can be reasonable when it avoids congestion and waiting times. Higher effective velocity even correlates negatively with the game score, which contradicts the intuition that faster is better.

These findings were additionally validated against a real world benchmark, the championship game of RoboCup 2025 in Salvador. The winning run showed a completion rate of 100 percent at a moderate velocity, matching the pattern found across the simulation dataset.

## What is in this repository

This repository holds the analytics and backend side of the project:

OCEL and KPI pipeline (Python, in ocel/): construction of the object-centric event logs, the data-driven enrichment (expected durations, distance estimation), KPI derivation, and the statistical analysis.
Data import and preprocessing (Python, in data/game_report/): importing and filtering the simulation game reports.
KPI API (Node.js, Express, in api/ and app.js): endpoints that compute and serve KPI averages and per-game reports.

On top of this, I built a three-level analytics dashboard (single-game diagnostics, cross-game analytics, and a control panel that triggers the full processing pipeline from the browser). The dashboard was integrated into the existing RCLL RefBox frontend, which lives in a separate repository: https://github.com/hakanhkl/rcll-refbox-frontend

## Authorship and prior work

This repository is a fork of the RCLL backend by the Knowledge-Based Systems Group: https://github.com/robocup-logistics/mongodb-backend

The base backend (the game report service, database connection, and RefBox integration) was written by Christian Koch and Tarik Viehmann. My contribution, as part of my bachelor's thesis, is the OCEL and KPI analysis layer (ocel/ and data/game_report/), the KPI API endpoints that expose it, and the analytics dashboard in the frontend repository.

The work builds on two prior foundations: the simulation dataset was provided by Jord, and the object-centric event log extraction builds on the master's thesis of Jord Piciri. The KPI methodology, the data-driven enrichment, the ISO 22400 alignment, and the dashboard are my own contribution.

## Thesis

The full thesis is included in this repository: [thesis.pdf](./thesis.pdf)

Title: Deriving KPIs from OCEL in the RoboCup Logistics League
Author: Hakan Hökelekli
Adviser: M.Sc. Tarik Viehmann
Examiners: Prof. Dr. Gerhard Lakemeyer and Prof. Dr. Ir. Wil M. P. van der Aalst
Knowledge-Based Systems Group and Process and Data Science Group, RWTH Aachen University

## Tech stack

Analysis: Python (pandas, numpy, scipy, pm4py, seaborn, matplotlib)
Backend: Node.js, Express
Database: MongoDB
Dashboard (separate repository): Vue.js, TypeScript, Chart.js

## Configuration

Configuration is read from environment variables. Copy .env.example to .env and adjust the values:

```
DB_URL=mongodb://127.0.0.1:27017/
DB_NAME=rcll
```

## Note

This repository is preserved as a portfolio piece and thesis artifact. It is not actively maintained.
