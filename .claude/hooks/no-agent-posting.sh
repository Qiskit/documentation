#!/usr/bin/env bash
cmd=$(jq -r '.tool_input.command // ""')

if echo "$cmd" | grep -Eq 'gh +(pr|issue) +(create|comment|review|edit|close|reopen)|gh +api .*(-X|--method)[ =]*(POST|PATCH|PUT|DELETE)'; then
  jq -n '{
    hookSpecificOutput: {
      hookEventName: "PreToolUse",
      permissionDecision: "deny",
      permissionDecisionReason: "Qiskit/documentation forbids agents from posting. Ask the user to submit this themselves (CONTRIBUTING.md#use-of-generative-ai)."
    }
  }'
fi
exit 0
