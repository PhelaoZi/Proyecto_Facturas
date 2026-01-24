Title: Google Antigravity Documentation

URL Source: https://antigravity.google/docs/browser-subagent

Markdown Content:
Google Antigravity Documentation
===============

[](https://antigravity.google/)

 Product 

 Use Cases keyboard_arrow_down

 Pricing 

 Blog 

 Resources keyboard_arrow_down

 Download download

 menu 

 Product  Use Cases keyboard_arrow_down

Built for developers in the agent-first era

Explore how Google Antigravity helps you build

[See overview](https://antigravity.google/use-cases)

[workspaces Professional keyboard_arrow_right](https://antigravity.google/use-cases/professional)[code_blocks Frontend keyboard_arrow_right](https://antigravity.google/use-cases/frontend)[stacks Fullstack keyboard_arrow_right](https://antigravity.google/use-cases/fullstack)

 Pricing  Blog  Resources keyboard_arrow_down

Everything you need to stay up-to-date and get help

[Documentation keyboard_arrow_right](https://antigravity.google/docs)[Changelog keyboard_arrow_right](https://antigravity.google/changelog)[Support keyboard_arrow_right](https://antigravity.google/support)[Press keyboard_arrow_right](https://antigravity.google/press)

[Home expand_more](https://antigravity.google/docs/home)

[Getting Started](https://antigravity.google/docs/get-started)

[Agent expand_more](https://antigravity.google/docs/agent)

[Models](https://antigravity.google/docs/models)

[Agent Modes / Settings](https://antigravity.google/docs/agent-modes-settings)

[Rules / Workflows](https://antigravity.google/docs/rules-workflows)

[Skills](https://antigravity.google/docs/skills)

[Task Groups](https://antigravity.google/docs/task-groups)

[Browser Subagent](https://antigravity.google/docs/browser-subagent)

[Secure Mode](https://antigravity.google/docs/secure-mode)

Tools expand_more 

[MCP](https://antigravity.google/docs/mcp)

[Artifacts expand_more](https://antigravity.google/docs/artifacts)

[Task List](https://antigravity.google/docs/task-list)

[Implementation Plan](https://antigravity.google/docs/implementation-plan)

[Walkthrough](https://antigravity.google/docs/walkthrough)

[Screenshots](https://antigravity.google/docs/screenshots)

[Browser Recordings](https://antigravity.google/docs/browser-recordings)

[Knowledge](https://antigravity.google/docs/knowledge)

[Editor expand_more](https://antigravity.google/docs/editor)

[Tab](https://antigravity.google/docs/tab)

[Command](https://antigravity.google/docs/command)

[Agent Side Panel](https://antigravity.google/docs/agent-side-panel)

[Review Changes + Source Control](https://antigravity.google/docs/review-changes-editor)

[Agent Manager expand_more](https://antigravity.google/docs/agent-manager)

[Workspaces expand_more](https://antigravity.google/docs/workspaces)

[Playground](https://antigravity.google/docs/playground)

[Inbox](https://antigravity.google/docs/inbox)

[Conversation View expand_more](https://antigravity.google/docs/conversation-view)

[Browser Subagent View](https://antigravity.google/docs/browser-subagent-view)

[Panes](https://antigravity.google/docs/panes)

[Review Changes + Source Control](https://antigravity.google/docs/review-changes-manager)

[Changes Sidebar](https://antigravity.google/docs/changes-sidebar)

[Terminal](https://antigravity.google/docs/terminal)

[Files](https://antigravity.google/docs/files)

[Browser expand_more](https://antigravity.google/docs/browser)

[Chrome Extension](https://antigravity.google/docs/chrome-extension)

[Allowlist / Denylist](https://antigravity.google/docs/allowlist-denylist)

[Separate Chrome Profile](https://antigravity.google/docs/separate-chrome-profile)

[Plans](https://antigravity.google/docs/plans)

[Settings](https://antigravity.google/docs/settings)

[FAQ](https://antigravity.google/docs/faq)

*   side_navigation
*   [Agent](https://antigravity.google/docs/agent)
>*   Browser Subagent

Browser Subagent
================

When the agent wants to interact with the browser, it invokes a browser subagent to handle the task at hand. The browser subagent runs a model specialized to operate on the pages that are open within the Antigravity-managed browser, which is different from the model you selected for the main agent.

This subagent has access to a variety of tools that are necessary to control your browser, including clicking, scrolling, typing, reading console logs, and more. It can also read your open pages through DOM capture, screenshots, or markdown parsing, as well as taking videos.

While the agent is controlling a page, it will show an overlay on the page with a blue border and a small panel with short descriptions of the actions being taken. When this is shown, you will not be allowed to interact with the page to ensure it doesn’t get confused by your actions.

The browser subagent can act on tabs that are not focused, so you are free to open other tabs and use them uninterrupted as it works.

[Task Groups](https://antigravity.google/docs/task-groups)

[Secure Mode](https://antigravity.google/docs/secure-mode)

On this Page
*   [Browser Subagent](https://antigravity.google/)