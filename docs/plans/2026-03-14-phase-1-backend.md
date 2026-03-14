# Phase 1 Backend Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build the backend service for GitHub App ingestion, SQLite persistence, historical backfill, and weekly reporting.

**Architecture:** A FastAPI service receives GitHub webhooks, stores raw payloads and normalized records in SQLite, exposes read APIs for analytics, and generates weekly report snapshots from the same data model. Historical completeness comes from a manual backfill endpoint that uses GitHub App installation tokens.

**Tech Stack:** Python 3.13, FastAPI, SQLAlchemy, APScheduler, httpx, PyJWT, OpenAI SDK, pytest

---

This implementation is intentionally backend-only. The terminal CLI will be implemented in Phase 2 against the stable APIs produced here.
