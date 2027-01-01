# Verify coordinated sessions before dispatch

## Why
A launch request can succeed while the running session uses different
permissions or cannot reach peers. An idle session may still need intervention.

## What Changes
For [Issue 39](https://github.com/canzheng/workflow-skills/issues/39), require
fresh host observations at launch and recovery. Preserve the existing separation
of readiness, claims, authentication, communication and delivery evidence.

## Impact
Update the installed contract, skills, consumer guidance, snapshot checks
and tests. Standalone use, installation layout and host policy remain unchanged.
