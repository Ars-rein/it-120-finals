# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Flask (Python 3.12) with server-rendered Jinja templates, plain CSS and small vanilla JavaScript, backed by PostgreSQL. Runs in Docker Compose. Chosen by the user.

## Users

Members of a student organization or class group who share files with each other: reports, meeting minutes, letters and requirements. They come either to file something they just finished or to find something another member filed, often shortly before it is due.

## Product Purpose

A shared place to upload, organize and retrieve the group's documents. It succeeds when a member can file a document in under a minute and any other member can find it again without asking who has the latest copy.

## Operating Context

Built as the IT 120 final project at Caraga State University. It is demonstrated live and on video, and evaluated on working features, a visible Repository pattern, and its Docker setup. Every group member must be able to explain it.

## Capabilities and Constraints

- Accounts: register, log in, log out.
- Upload one or several files; folders; tags; search; filter by folder, type and tag; sort; preview; download; edit details; trash with restore; permanent delete.
- All members can view and download everything. Only the uploader can edit, trash or delete a document.
- No roles and no version history.
- Fonts and scripts are served by the app itself, so it works without internet access.

## Evidence on Hand

No real organization documents were supplied. Sample documents are synthetic and must be labelled as sample data.

## Product Principles

1. Finding a document comes before everything else on the screen.
2. Filing must be quick; details can be added or corrected later.
3. Nothing disappears by accident: deleting goes through the trash.
4. Say who filed a document and when, so members trust that they have the right copy.

## Accessibility & Inclusion

Usable by keyboard and on a phone. Target WCAG 2.1 AA contrast.
