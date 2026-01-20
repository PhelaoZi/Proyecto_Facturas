# CLAUDE_MCP.md - Model Context Protocol (MCP) Complete Documentation

> **For Claude Code**: This file consolidates all Model Context Protocol (MCP) documentation to enable implementation of an LLM-PostgreSQL integration via MCP. This documentation covers the complete MCP specification (Protocol Revision 2025-11-25) for client-server communication, tools, resources, prompts, and database integration patterns.

---

## Table of Contents

1. [Overview & Introduction](#overview--introduction)
2. [Architecture](#architecture)
3. [Base Protocol](#base-protocol)
4. [Server Features](#server-features)
5. [Client Features](#client-features)
6. [Utilities](#utilities)
7. [Security & Best Practices](#security--best-practices)
8. [Implementation Guides](#implementation-guides)
9. [Examples & Use Cases](#examples--use-cases)
10. [PostgreSQL Integration Patterns](#postgresql-integration-patterns)

---

## Overview & Introduction

### What is MCP?

The **Model Context Protocol (MCP)** is an open protocol that enables seamless integration between LLM applications and external data sources and tools. It provides a standardized way to connect LLMs with the context they need, whether building an AI-powered IDE, enhancing a chat interface, or creating custom AI workflows.

**Protocol Version**: 2025-11-25 (Current)
**Specification Format**: YYYY-MM-DD (indicates last backwards incompatible change)
**Schema Definition**: TypeScript schema at `github.com/modelcontextprotocol/specification/blob/main/schema/2025-11-25/schema.ts`

### Key Principles

MCP enables powerful capabilities through:

1. **Standardized Communication**: JSON-RPC 2.0 message format
2. **Stateful Connections**: Persistent sessions with capability negotiation
3. **Three-Tier Architecture**: Hosts, Clients, and Servers
4. **Rich Features**: Resources, Prompts, Tools, Sampling, Roots, Elicitation
5. **Security First**: User consent, data privacy, tool safety

### Core Capabilities

MCP provides:

- **Contextual Information Sharing**: Resources and data for language models
- **Tool Exposure**: Executable functions for AI systems
- **Composable Integrations**: Build complex workflows
- **Cross-Platform Support**: Works with Claude, OpenAI, Gemini, and more

### Terminology

**Key Words** (as per BCP 14, RFC 2119, RFC 8174):
- **MUST**, **REQUIRED**, **SHALL**: Absolute requirement
- **MUST NOT**, **SHALL NOT**: Absolute prohibition
- **SHOULD**, **RECOMMENDED**: Strong suggestion (may ignore with justification)
- **SHOULD NOT**, **NOT RECOMMENDED**: Strong discouragement
- **MAY**, **OPTIONAL**: Truly optional

---

## Architecture

### Three-Component Model

MCP uses a client-server architecture with three main components:

```
┌─────────────────────────────────────────────────────┐
│                    MCP Host                         │
│  (LLM Application - Claude Desktop, IDEs, etc.)     │
│                                                     │
│  ┌───────────────────────────────────────────┐     │
│  │           MCP Client                      │     │
│  │  (Connector within host application)      │     │
│  └───────────┬───────────────────────────────┘     │
└──────────────┼─────────────────────────────────────┘
               │ JSON-RPC 2.0 Messages
               │ (STDIO, SSE, HTTP)
               ▼
┌──────────────────────────────────────────────────────┐
│               MCP Server                             │
│  (Service providing context and capabilities)        │
│  - PostgreSQL, Filesystem, Git, Memory, etc.         │
└──────────────────────────────────────────────────────┘
```

#### 1. Hosts
- **Definition**: LLM applications that initiate connections
- **Examples**: Claude Desktop, VS Code, Continue, Cursor, Cline
- **Responsibilities**:
  - Manage client lifecycle
  - Present UI to users
  - Orchestrate LLM interactions

#### 2. Clients
- **Definition**: Connectors within the host application
- **Responsibilities**:
  - Establish connections to servers
  - Handle protocol messages
  - Manage capabilities
  - Execute sampling requests

#### 3. Servers
- **Definition**: Services that provide context and capabilities
- **Examples**: Database servers, file systems, APIs, memory stores
- **Responsibilities**:
  - Expose resources, prompts, and tools
  - Process requests
  - Maintain state (when needed)

### Communication Flow

```mermaid
sequenceDiagram
    participant User
    participant Host
    participant Client
    participant Server

    User->>Host: Interact with AI
    Host->>Client: Request context/action
    Client->>Server: JSON-RPC request
    Server->>Client: JSON-RPC response
    Client->>Host: Provide context/result
    Host->>User: Present response
```

### Protocol Layers

```
┌────────────────────────────────────────┐
│     Application Layer                  │
│  (Resources, Prompts, Tools)           │
├────────────────────────────────────────┤
│     Protocol Layer                     │
│  (Lifecycle, Capabilities, Messages)   │
├────────────────────────────────────────┤
│     Transport Layer                    │
│  (STDIO, SSE, Streamable HTTP)         │
└────────────────────────────────────────┘
```

---

## Base Protocol

### Protocol Overview

MCP uses **JSON-RPC 2.0** as its message format with these characteristics:

- **Stateful connections**: Persistent sessions
- **Capability negotiation**: Explicit feature declaration
- **Bidirectional communication**: Both parties can send requests
- **Multiple transports**: STDIO, SSE (Server-Sent Events), Streamable HTTP

### Lifecycle

#### 1. Initialization

The initialization phase establishes the connection and negotiates capabilities between client and server.

**Client → Server: Initialize Request**

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "initialize",
  "params": {
    "protocolVersion": "2025-11-25",
    "capabilities": {
      "roots": {
        "listChanged": true
      },
      "sampling": {},
      "elicitation": {
        "form": {},
        "url": {}
      },
      "tasks": {
        "list": {},
        "cancel": {},
        "requests": {
          "sampling": {
            "createMessage": {}
          }
        }
      }
    },
    "clientInfo": {
      "name": "ExampleClient",
      "version": "1.0.0"
    }
  }
}
```

**Server → Client: Initialize Response**

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "protocolVersion": "2025-11-25",
    "capabilities": {
      "logging": {},
      "prompts": {
        "listChanged": true
      },
      "resources": {
        "subscribe": true,
        "listChanged": true
      },
      "tools": {
        "listChanged": true
      },
      "tasks": {
        "list": {},
        "cancel": {},
        "requests": {
          "tools": {
            "call": {}
          }
        }
      }
    },
    "serverInfo": {
      "name": "ExampleServer",
      "version": "1.0.0"
    }
  }
}
```

**Client → Server: Initialized Notification**

```json
{
  "jsonrpc": "2.0",
  "method": "notifications/initialized"
}
```

#### 2. Capability Negotiation

**Server Capabilities**:
- `prompts`: Prompt templates (with `listChanged` for dynamic updates)
- `resources`: Context data (with `subscribe` for subscriptions, `listChanged` for updates)
- `tools`: Executable functions (with `listChanged` for dynamic updates)
- `logging`: Structured logging support
- `tasks`: Task-augmented requests for long-running operations

**Client Capabilities**:
- `roots`: Filesystem boundaries
- `sampling`: Server-initiated LLM requests
- `elicitation`: Server requests for user input (form and/or URL mode)
- `tasks`: Task-augmented request handling

#### 3. Version Negotiation

- **Format**: `YYYY-MM-DD` (e.g., `2025-11-25`)
- **Current Version**: `2025-11-25`
- **Compatibility**: Clients and servers MAY support multiple versions
- **Session Agreement**: MUST agree on single version for session
- **Failure Handling**: Graceful termination if no compatible version

#### 4. Message Exchange

After initialization, both parties can:
- Send requests and receive responses
- Send notifications (no response expected)
- Handle errors with standard JSON-RPC error codes

#### 5. Shutdown

**Graceful Shutdown Flow**:

```json
// Client → Server
{
  "jsonrpc": "2.0",
  "id": 999,
  "method": "shutdown"
}

// Server → Client
{
  "jsonrpc": "2.0",
  "id": 999,
  "result": {}
}

// Connection closes
```

### Transports

MCP supports three transport mechanisms:

#### 1. STDIO Transport

**Characteristics**:
- **Use Case**: Local process communication
- **Channel**: Standard input/output streams
- **Message Format**: JSON-RPC over newline-delimited JSON

**Example Server Configuration**:

```json
{
  "mcpServers": {
    "postgres": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-postgres",
               "postgresql://user:pass@localhost:5432/dbname"],
      "env": {
        "DATABASE_URL": "postgresql://user:pass@localhost:5432/dbname"
      }
    }
  }
}
```

**Communication**:
- Client writes requests to server's STDIN
- Server writes responses to STDOUT
- Server MAY write logs to STDERR (non-protocol messages)

#### 2. SSE (Server-Sent Events) Transport

**Characteristics**:
- **Use Case**: Remote servers over HTTP
- **Direction**: Server → Client (unidirectional events)
- **Message Format**: SSE event stream

**Deprecated**: SSE transport is deprecated in favor of Streamable HTTP.

**Connection Pattern**:

```
Client → Server: HTTP GET /sse
Server → Client: SSE stream with events

Client → Server: HTTP POST /messages (for client-to-server messages)
```

**SSE Message Format**:

```
event: message
data: {"jsonrpc":"2.0","id":1,"result":{...}}

event: endpoint
data: /messages
```

#### 3. Streamable HTTP Transport

**Characteristics**:
- **Use Case**: Modern remote server communication
- **Direction**: Bidirectional
- **Message Format**: JSON-RPC over HTTP with streaming

**Endpoints**:
- **Client → Server**: POST to server URL
- **Server → Client**: Server upgrades to SSE stream in response

**Request Headers**:

```http
POST /mcp HTTP/1.1
Host: example.com
Content-Type: application/json
Origin: https://client.example.com
```

**Security**:
- Servers MUST validate `Origin` header
- Return HTTP 403 Forbidden for invalid origins
- Use HTTPS in production

### Authorization

MCP supports **OAuth 2.1** for secure authentication with remote servers.

#### Authorization Flow

**1. Client Discovery** (via WWW-Authenticate header or .well-known):

```http
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer realm="MCP Server",
  authorization_server="https://auth.example.com"
```

**2. Authorization Server Metadata** (OpenID Connect Discovery):

```json
GET https://auth.example.com/.well-known/openid-configuration

{
  "issuer": "https://auth.example.com",
  "authorization_endpoint": "https://auth.example.com/oauth/authorize",
  "token_endpoint": "https://auth.example.com/oauth/token",
  "scopes_supported": ["read", "write", "admin"]
}
```

**3. Client Registration** (OAuth Client ID Metadata Document):

```json
{
  "client_id": "https://client.example.com/mcp-client.json",
  "client_name": "My MCP Client",
  "redirect_uris": ["https://client.example.com/oauth/callback"],
  "grant_types": ["authorization_code"],
  "response_types": ["code"],
  "token_endpoint_auth_method": "none"
}
```

**4. Authorization Request**:

```http
GET https://auth.example.com/oauth/authorize?
  response_type=code&
  client_id=https://client.example.com/mcp-client.json&
  redirect_uri=https://client.example.com/oauth/callback&
  scope=read write&
  state=abc123&
  code_challenge=xyz&
  code_challenge_method=S256
```

**5. Token Exchange**:

```http
POST https://auth.example.com/oauth/token
Content-Type: application/x-www-form-urlencoded

grant_type=authorization_code&
code=AUTH_CODE&
redirect_uri=https://client.example.com/oauth/callback&
client_id=https://client.example.com/mcp-client.json&
code_verifier=VERIFIER
```

**6. Token Response**:

```json
{
  "access_token": "eyJhbGc...",
  "token_type": "Bearer",
  "expires_in": 3600,
  "refresh_token": "refresh_xyz",
  "scope": "read write"
}
```

**7. Authenticated Request**:

```http
POST /mcp HTTP/1.1
Authorization: Bearer eyJhbGc...
Content-Type: application/json

{"jsonrpc":"2.0","method":"resources/list","id":1}
```

#### Incremental Scope Consent

When server needs additional scopes:

```http
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer realm="MCP Server",
  scope="admin",
  error="insufficient_scope"
```

Client re-initiates authorization with expanded scope.

### JSON-RPC Message Format

#### Request Format

```json
{
  "jsonrpc": "2.0",
  "id": "unique-request-id",
  "method": "method_name",
  "params": {
    "param1": "value1",
    "_meta": {
      "progressToken": "progress-123"
    }
  }
}
```

#### Response Format

```json
{
  "jsonrpc": "2.0",
  "id": "unique-request-id",
  "result": {
    "data": "response data",
    "_meta": {
      "custom": "metadata"
    }
  }
}
```

#### Error Format

```json
{
  "jsonrpc": "2.0",
  "id": "unique-request-id",
  "error": {
    "code": -32600,
    "message": "Invalid Request",
    "data": {
      "details": "Additional error information"
    }
  }
}
```

#### Notification Format

```json
{
  "jsonrpc": "2.0",
  "method": "notifications/message",
  "params": {
    "level": "info",
    "data": "notification data"
  }
}
```

#### Standard Error Codes

| Code    | Message                 | Meaning                                      |
|---------|-------------------------|----------------------------------------------|
| -32700  | Parse error             | Invalid JSON                                 |
| -32600  | Invalid Request         | JSON-RPC format error                        |
| -32601  | Method not found        | Method doesn't exist or not available        |
| -32602  | Invalid params          | Invalid method parameters                    |
| -32603  | Internal error          | Server internal error                        |
| -32042  | URLElicitationRequired  | URL mode elicitation required                |

---

## Server Features

Servers expose three primary primitives to clients:

### 1. Resources

**Definition**: Context and data for users or AI models to use.

**Control**: Application-controlled (client manages which resources are attached)

**Use Cases**: File contents, database records, API responses, git history

#### Resource Structure

```json
{
  "uri": "file:///path/to/file.txt",
  "name": "Configuration File",
  "description": "Application configuration",
  "mimeType": "text/plain"
}
```

#### Listing Resources

**Request**:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "resources/list",
  "params": {
    "cursor": "optional-cursor"
  }
}
```

**Response**:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "resources": [
      {
        "uri": "postgres://table/users",
        "name": "Users Table",
        "description": "User records from database",
        "mimeType": "application/json"
      }
    ],
    "nextCursor": "next-page-token"
  }
}
```

#### Reading Resources

**Request**:

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "resources/read",
  "params": {
    "uri": "postgres://table/users"
  }
}
```

**Response**:

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "contents": [
      {
        "uri": "postgres://table/users",
        "mimeType": "application/json",
        "text": "[{\"id\":1,\"name\":\"Alice\"},{\"id\":2,\"name\":\"Bob\"}]"
      }
    ]
  }
}
```

#### Resource Templates

Dynamic resources with URI templates:

```json
{
  "uriTemplate": "postgres://query/{sql}",
  "name": "SQL Query",
  "description": "Execute arbitrary SQL query",
  "mimeType": "application/json"
}
```

Usage:

```json
{
  "uri": "postgres://query/SELECT * FROM users WHERE age > 25"
}
```

#### Resource Subscriptions

Clients can subscribe to resource updates:

**Subscribe Request**:

```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "resources/subscribe",
  "params": {
    "uri": "postgres://table/users"
  }
}
```

**Update Notification**:

```json
{
  "jsonrpc": "2.0",
  "method": "notifications/resources/updated",
  "params": {
    "uri": "postgres://table/users"
  }
}
```

### 2. Prompts

**Definition**: Templated messages and workflows for users.

**Control**: User-controlled (invoked by user choice)

**Use Cases**: Slash commands, menu options, predefined workflows

#### Prompt Structure

```json
{
  "name": "code_review",
  "description": "Review code for best practices",
  "arguments": [
    {
      "name": "language",
      "description": "Programming language",
      "required": true
    },
    {
      "name": "code",
      "description": "Code to review",
      "required": true
    }
  ]
}
```

#### Listing Prompts

**Request**:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "prompts/list"
}
```

**Response**:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "prompts": [
      {
        "name": "sql_query_help",
        "description": "Help writing SQL queries",
        "arguments": [
          {
            "name": "table",
            "description": "Table name",
            "required": true
          }
        ]
      }
    ]
  }
}
```

#### Getting Prompt

**Request**:

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "prompts/get",
  "params": {
    "name": "sql_query_help",
    "arguments": {
      "table": "users"
    }
  }
}
```

**Response**:

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "description": "SQL query assistance for users table",
    "messages": [
      {
        "role": "user",
        "content": {
          "type": "text",
          "text": "Help me write a SQL query for the users table. I want to select all users who registered in the last 30 days."
        }
      }
    ]
  }
}
```

### 3. Tools

**Definition**: Functions for the AI model to execute.

**Control**: Model-controlled (LLM decides when to call)

**Use Cases**: API calls, database writes, file operations, calculations

#### Tool Structure

```json
{
  "name": "execute_sql",
  "description": "Execute a SQL query on the database",
  "inputSchema": {
    "type": "object",
    "properties": {
      "query": {
        "type": "string",
        "description": "SQL query to execute"
      },
      "readonly": {
        "type": "boolean",
        "description": "Whether query is read-only",
        "default": true
      }
    },
    "required": ["query"]
  },
  "execution": {
    "taskSupport": "optional"
  }
}
```

#### Listing Tools

**Request**:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/list"
}
```

**Response**:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "tools": [
      {
        "name": "query_database",
        "description": "Query PostgreSQL database",
        "inputSchema": {
          "type": "object",
          "properties": {
            "sql": {
              "type": "string",
              "description": "SELECT query to run"
            }
          },
          "required": ["sql"]
        }
      },
      {
        "name": "insert_record",
        "description": "Insert a record into database",
        "inputSchema": {
          "type": "object",
          "properties": {
            "table": {"type": "string"},
            "data": {"type": "object"}
          },
          "required": ["table", "data"]
        }
      }
    ]
  }
}
```

#### Calling Tools

**Request**:

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/call",
  "params": {
    "name": "query_database",
    "arguments": {
      "sql": "SELECT * FROM users WHERE age > 25"
    }
  }
}
```

**Response**:

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "Found 15 users:\n[{\"id\":1,\"name\":\"Alice\",\"age\":30}...]"
      }
    ],
    "isError": false
  }
}
```

#### Tool Naming Guidelines

- Use lowercase with underscores (snake_case)
- Be specific and descriptive
- Include resource/action pattern when appropriate
- Examples: `query_database`, `get_user_by_id`, `create_invoice`

#### Parallel Tool Execution

LLMs can request multiple tool calls simultaneously:

**Request**:

```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "sampling/createMessage",
  "params": {
    "messages": [...],
    "toolChoice": "auto",
    "parallelToolCalls": true
  }
}
```

**Response with Multiple Tool Calls**:

```json
{
  "role": "assistant",
  "content": [
    {
      "type": "tool_use",
      "id": "call_1",
      "name": "query_database",
      "input": {"sql": "SELECT * FROM users"}
    },
    {
      "type": "tool_use",
      "id": "call_2",
      "name": "query_database",
      "input": {"sql": "SELECT * FROM orders"}
    }
  ]
}
```

---

## Client Features

Clients can offer these features to servers:

### 1. Sampling

**Definition**: Server-initiated requests for LLM completions.

**Use Case**: Servers can ask the LLM to process information without client explicitly requesting it.

#### Creating Message

**Request**:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "sampling/createMessage",
  "params": {
    "messages": [
      {
        "role": "user",
        "content": {
          "type": "text",
          "text": "What is the capital of France?"
        }
      }
    ],
    "modelPreferences": {
      "hints": [
        {"name": "claude-3-5-sonnet-20241022"}
      ],
      "intelligencePriority": 0.8,
      "speedPriority": 0.5,
      "costPriority": 0.3
    },
    "systemPrompt": "You are a helpful assistant.",
    "includeContext": "thisServer",
    "maxTokens": 100
  }
}
```

**Response**:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "role": "assistant",
    "content": {
      "type": "text",
      "text": "The capital of France is Paris."
    },
    "model": "claude-3-5-sonnet-20241022",
    "stopReason": "endTurn"
  }
}
```

#### Model Preferences

- `hints`: Suggested models (array of model names)
- `intelligencePriority`: 0-1 (prefer more capable models)
- `speedPriority`: 0-1 (prefer faster models)
- `costPriority`: 0-1 (prefer cheaper models)

#### Context Inclusion

- `"none"`: No additional context
- `"thisServer"`: Include context from this server only
- `"allServers"`: Include context from all connected servers

#### Tool Use in Sampling

Servers can provide tools for the LLM to use during sampling:

```json
{
  "method": "sampling/createMessage",
  "params": {
    "messages": [...],
    "tools": [
      {
        "name": "calculate",
        "description": "Perform calculation",
        "inputSchema": {
          "type": "object",
          "properties": {
            "expression": {"type": "string"}
          }
        }
      }
    ],
    "toolChoice": "auto"
  }
}
```

### 2. Roots

**Definition**: Filesystem boundaries that servers can operate within.

**Use Case**: Servers need to know which directories/files they have access to.

#### Listing Roots

**Request** (Server → Client):

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "roots/list"
}
```

**Response** (Client → Server):

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "roots": [
      {
        "uri": "file:///home/user/projects/myproject",
        "name": "My Project"
      },
      {
        "uri": "file:///home/user/data",
        "name": "Data Directory"
      }
    ]
  }
}
```

#### Root List Changes

When roots change, clients send notification:

```json
{
  "jsonrpc": "2.0",
  "method": "notifications/roots/list_changed"
}
```

### 3. Elicitation

**Definition**: Server requests for additional information from users.

**Modes**:
- **Form Mode**: Structured data collection in-band (data exposed to client)
- **URL Mode**: Out-of-band interaction via URL (data NOT exposed to client)

#### Form Mode Elicitation

**Request**:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "elicitation/create",
  "params": {
    "mode": "form",
    "message": "Please provide database connection details",
    "requestedSchema": {
      "type": "object",
      "properties": {
        "host": {
          "type": "string",
          "description": "Database host",
          "default": "localhost"
        },
        "port": {
          "type": "number",
          "minimum": 1,
          "maximum": 65535,
          "default": 5432
        },
        "database": {
          "type": "string",
          "description": "Database name"
        },
        "ssl": {
          "type": "boolean",
          "description": "Use SSL connection",
          "default": true
        }
      },
      "required": ["host", "database"]
    }
  }
}
```

**Response**:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "action": "accept",
    "content": {
      "host": "db.example.com",
      "port": 5432,
      "database": "myapp_production",
      "ssl": true
    }
  }
}
```

#### Response Actions

- `"accept"`: User approved and submitted data
- `"decline"`: User explicitly declined
- `"cancel"`: User dismissed without choice

#### URL Mode Elicitation

**Use Case**: Sensitive data collection (credentials, OAuth, payments)

**Request**:

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "elicitation/create",
  "params": {
    "mode": "url",
    "elicitationId": "550e8400-e29b-41d4-a716-446655440000",
    "url": "https://auth.example.com/connect",
    "message": "Please authorize access to your database"
  }
}
```

**Response**:

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "action": "accept"
  }
}
```

**Completion Notification** (after user completes OAuth flow):

```json
{
  "jsonrpc": "2.0",
  "method": "notifications/elicitation/complete",
  "params": {
    "elicitationId": "550e8400-e29b-41d4-a716-446655440000"
  }
}
```

#### Elicitation Schema Types

**1. String**:
```json
{
  "type": "string",
  "title": "Email",
  "description": "Your email address",
  "format": "email",
  "minLength": 5,
  "maxLength": 100,
  "pattern": "^[a-z0-9._%+-]+@[a-z0-9.-]+\\.[a-z]{2,}$",
  "default": "user@example.com"
}
```

**2. Number**:
```json
{
  "type": "number",
  "title": "Age",
  "minimum": 0,
  "maximum": 120,
  "default": 25
}
```

**3. Boolean**:
```json
{
  "type": "boolean",
  "title": "Enable SSL",
  "default": true
}
```

**4. Enum (Single-select)**:
```json
{
  "type": "string",
  "title": "Environment",
  "oneOf": [
    {"const": "dev", "title": "Development"},
    {"const": "staging", "title": "Staging"},
    {"const": "prod", "title": "Production"}
  ],
  "default": "dev"
}
```

**5. Enum (Multi-select)**:
```json
{
  "type": "array",
  "title": "Features",
  "minItems": 1,
  "maxItems": 3,
  "items": {
    "anyOf": [
      {"const": "logging", "title": "Logging"},
      {"const": "metrics", "title": "Metrics"},
      {"const": "tracing", "title": "Tracing"}
    ]
  },
  "default": ["logging", "metrics"]
}
```

---

## Utilities

### 1. Logging

**Purpose**: Structured log messages from servers to clients.

**Log Levels** (RFC 5424):
- `debug`: Detailed debugging information
- `info`: General informational messages
- `notice`: Normal but significant events
- `warning`: Warning conditions
- `error`: Error conditions
- `critical`: Critical conditions
- `alert`: Action must be taken immediately
- `emergency`: System is unusable

#### Setting Log Level

**Request**:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "logging/setLevel",
  "params": {
    "level": "info"
  }
}
```

#### Log Message Notification

```json
{
  "jsonrpc": "2.0",
  "method": "notifications/message",
  "params": {
    "level": "error",
    "logger": "database",
    "data": {
      "error": "Connection failed",
      "details": {
        "host": "localhost",
        "port": 5432
      }
    }
  }
}
```

### 2. Progress Tracking

**Purpose**: Report progress for long-running operations.

**Including Progress Token**:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "bulk_import",
    "arguments": {"file": "data.csv"},
    "_meta": {
      "progressToken": "import-123"
    }
  }
}
```

**Progress Notification**:

```json
{
  "jsonrpc": "2.0",
  "method": "notifications/progress",
  "params": {
    "progressToken": "import-123",
    "progress": 50,
    "total": 100,
    "message": "Processing row 500 of 1000..."
  }
}
```

### 3. Cancellation

**Purpose**: Cancel in-progress requests.

**Cancellation Notification**:

```json
{
  "jsonrpc": "2.0",
  "method": "notifications/cancelled",
  "params": {
    "requestId": "123",
    "reason": "User requested cancellation"
  }
}
```

**Behavior**:
- Receivers SHOULD stop processing
- Receivers SHOULD free resources
- Receivers SHOULD NOT send response
- Senders SHOULD ignore late responses

**Note**: Cannot cancel `initialize` request or task-augmented requests (use `tasks/cancel` instead).

### 4. Ping

**Purpose**: Verify connection is alive.

**Request**:

```json
{
  "jsonrpc": "2.0",
  "id": 123,
  "method": "ping"
}
```

**Response**:

```json
{
  "jsonrpc": "2.0",
  "id": 123,
  "result": {}
}
```

### 5. Completion

**Purpose**: Autocompletion for prompt/resource arguments.

**Request**:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "completion/complete",
  "params": {
    "ref": {
      "type": "ref/prompt",
      "name": "sql_query"
    },
    "argument": {
      "name": "table",
      "value": "us"
    }
  }
}
```

**Response**:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "completion": {
      "values": ["users", "user_sessions", "user_preferences"],
      "total": 3,
      "hasMore": false
    }
  }
}
```

### 6. Pagination

**Purpose**: Handle large result sets.

**Cursor-Based Pagination**:

```json
// First request
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "resources/list"
}

// First response
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "resources": [...],
    "nextCursor": "eyJwYWdlIjogMn0="
  }
}

// Next page request
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "resources/list",
  "params": {
    "cursor": "eyJwYWdlIjogMn0="
  }
}
```

**Operations Supporting Pagination**:
- `resources/list`
- `resources/templates/list`
- `prompts/list`
- `tools/list`
- `tasks/list`

### 7. Tasks

**Purpose**: Durable state machines for long-running operations with polling and deferred result retrieval.

**Experimental Feature** (introduced in 2025-11-25)

#### Task Capabilities

**Server**:
```json
{
  "capabilities": {
    "tasks": {
      "list": {},
      "cancel": {},
      "requests": {
        "tools": {
          "call": {}
        }
      }
    }
  }
}
```

**Client**:
```json
{
  "capabilities": {
    "tasks": {
      "list": {},
      "cancel": {},
      "requests": {
        "sampling": {
          "createMessage": {}
        },
        "elicitation": {
          "create": {}
        }
      }
    }
  }
}
```

#### Creating Task

**Request**:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "process_large_dataset",
    "arguments": {"dataset": "users.csv"},
    "task": {
      "ttl": 3600000
    }
  }
}
```

**Response** (CreateTaskResult):

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "result": {
    "task": {
      "taskId": "786512e2-9e0d-44bd-8f29-789f320fe840",
      "status": "working",
      "statusMessage": "Processing dataset...",
      "createdAt": "2025-11-25T10:30:00Z",
      "lastUpdatedAt": "2025-11-25T10:30:00Z",
      "ttl": 3600000,
      "pollInterval": 5000
    }
  }
}
```

#### Task Status

- `working`: Currently being processed
- `input_required`: Needs input from requestor (call `tasks/result`)
- `completed`: Successfully completed
- `failed`: Did not complete successfully
- `cancelled`: Cancelled before completion

#### Polling Task

**Request**:

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tasks/get",
  "params": {
    "taskId": "786512e2-9e0d-44bd-8f29-789f320fe840"
  }
}
```

**Response**:

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "result": {
    "taskId": "786512e2-9e0d-44bd-8f29-789f320fe840",
    "status": "completed",
    "createdAt": "2025-11-25T10:30:00Z",
    "lastUpdatedAt": "2025-11-25T10:45:00Z",
    "ttl": 3600000
  }
}
```

#### Retrieving Task Result

**Request**:

```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "method": "tasks/result",
  "params": {
    "taskId": "786512e2-9e0d-44bd-8f29-789f320fe840"
  }
}
```

**Response** (actual tool result):

```json
{
  "jsonrpc": "2.0",
  "id": 3,
  "result": {
    "content": [
      {
        "type": "text",
        "text": "Processed 10,000 records successfully"
      }
    ],
    "isError": false,
    "_meta": {
      "io.modelcontextprotocol/related-task": {
        "taskId": "786512e2-9e0d-44bd-8f29-789f320fe840"
      }
    }
  }
}
```

#### Cancelling Task

**Request**:

```json
{
  "jsonrpc": "2.0",
  "id": 4,
  "method": "tasks/cancel",
  "params": {
    "taskId": "786512e2-9e0d-44bd-8f29-789f320fe840"
  }
}
```

**Response**:

```json
{
  "jsonrpc": "2.0",
  "id": 4,
  "result": {
    "taskId": "786512e2-9e0d-44bd-8f29-789f320fe840",
    "status": "cancelled",
    "statusMessage": "Cancelled by user request",
    "createdAt": "2025-11-25T10:30:00Z",
    "lastUpdatedAt": "2025-11-25T10:35:00Z",
    "ttl": 3600000
  }
}
```

#### Task-Level Tool Support

Tools can declare task support:

```json
{
  "name": "long_operation",
  "description": "Long-running operation",
  "inputSchema": {...},
  "execution": {
    "taskSupport": "required"  // "required", "optional", or "forbidden"
  }
}
```

**Task Support Behavior**:
- `"forbidden"` (default): Tool MUST NOT be called as task
- `"optional"`: Tool MAY be called as task or normal request
- `"required"`: Tool MUST be called as task

---

## Security & Best Practices

### Security Principles

#### 1. User Consent and Control

- Users MUST explicitly consent to data access and operations
- Users MUST retain control over what data is shared and actions taken
- Provide clear UIs for reviewing and authorizing activities

#### 2. Data Privacy

- Hosts MUST obtain explicit user consent before exposing user data to servers
- Hosts MUST NOT transmit resource data elsewhere without user consent
- User data SHOULD be protected with appropriate access controls

#### 3. Tool Safety

- Tools represent arbitrary code execution and MUST be treated with caution
- Tool descriptions should be considered untrusted unless from trusted server
- Hosts MUST obtain explicit user consent before invoking any tool
- Users SHOULD understand what each tool does before authorizing

#### 4. LLM Sampling Controls

- Users MUST explicitly approve any LLM sampling requests
- Users SHOULD control:
  - Whether sampling occurs at all
  - The actual prompt that will be sent
  - What results the server can see
- Protocol intentionally limits server visibility into prompts

### Security Best Practices

#### Server Authentication

**User Identification**:
- MUST NOT rely on client-provided user info (can be forged)
- SHOULD use OAuth 2.1 authorization server to identify users
- Derive user identity from verified credentials (e.g., `sub` claim in JWT)

#### Token Security

**Token Passthrough Prohibition**:
- Servers MUST NOT act as pass-through proxies for tokens
- Each server MUST have its own authentication with third-party services
- Use URL mode elicitation for third-party OAuth flows

**Token Storage**:
- Store tokens securely, bound to user identity
- Use encryption at rest for sensitive credentials
- Implement proper token refresh mechanisms

#### Input Validation

**All Inputs**:
- Validate all client-provided data
- Sanitize inputs to prevent injection attacks
- Return validation errors as Tool Execution Errors (not Protocol Errors) to enable model self-correction

**SQL Injection Prevention** (PostgreSQL servers):
```python
# BAD - Vulnerable to SQL injection
query = f"SELECT * FROM users WHERE name = '{user_input}'"

# GOOD - Use parameterized queries
cursor.execute("SELECT * FROM users WHERE name = %s", (user_input,))
```

#### Rate Limiting

Implement rate limiting on:
- Tool calls
- Resource reads
- Elicitation requests
- Logging messages

#### Phishing Prevention (URL Elicitation)

**Server Requirements**:
- MUST NOT include sensitive user data in elicitation URLs
- MUST NOT provide pre-authenticated URLs
- MUST verify user identity before accepting information
- SHOULD use session cookies or equivalent to verify user

**Client Requirements**:
- MUST NOT automatically pre-fetch URLs
- MUST NOT open URLs without explicit consent
- MUST show full URL to user
- SHOULD highlight domain to prevent spoofing
- SHOULD warn about suspicious URIs (Punycode, etc.)

#### Access Control

**Filesystem Access** (for file-based servers):
- Validate all paths against allowed roots
- Prevent path traversal attacks
- Use allowlists, not denylists
- Monitor for suspicious access patterns

**Database Access** (for database servers):
- Enforce row-level security where appropriate
- Use read-only connections when possible
- Implement query timeouts
- Log all database operations

#### Logging Security

Log messages MUST NOT contain:
- Credentials or secrets
- Personal identifying information (PII)
- Internal system details that could aid attacks

### Implementation Checklist

**For Server Implementers**:
- [ ] Implement OAuth 2.1 for remote servers
- [ ] Validate all inputs
- [ ] Use parameterized queries for databases
- [ ] Implement rate limiting
- [ ] Log security events
- [ ] Use HTTPS in production
- [ ] Store credentials securely
- [ ] Validate Origin headers (HTTP transport)
- [ ] Implement proper error handling
- [ ] Document security considerations

**For Client Implementers**:
- [ ] Request user consent before sharing data
- [ ] Request user consent before calling tools
- [ ] Display server information clearly
- [ ] Allow users to decline/cancel requests
- [ ] Implement rate limiting
- [ ] Validate server responses
- [ ] Handle malicious servers gracefully
- [ ] Provide security warnings when appropriate
- [ ] Log security events
- [ ] Implement safe URL handling (elicitation)

---

## Implementation Guides

### Building an MCP Server

#### 1. Choose Implementation Language

**Official SDKs**:
- **TypeScript**: `@modelcontextprotocol/sdk`
- **Python**: `mcp` package

#### 2. Basic Server Structure (Python)

```python
from mcp.server import Server
from mcp.types import Resource, Tool, TextContent, ImageContent
import mcp.server.stdio

# Create server
app = Server("my-database-server")

# Register capabilities
@app.list_resources()
async def list_resources() -> list[Resource]:
    return [
        Resource(
            uri="postgres://table/users",
            name="Users Table",
            mimeType="application/json",
            description="User records from database"
        )
    ]

@app.read_resource()
async def read_resource(uri: str) -> str:
    # Fetch data from database
    if uri == "postgres://table/users":
        users = fetch_users_from_db()
        return json.dumps(users)
    raise ValueError(f"Unknown resource: {uri}")

@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="query_database",
            description="Execute SQL query",
            inputSchema={
                "type": "object",
                "properties": {
                    "sql": {
                        "type": "string",
                        "description": "SELECT query"
                    }
                },
                "required": ["sql"]
            }
        )
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    if name == "query_database":
        results = execute_query(arguments["sql"])
        return [TextContent(
            type="text",
            text=json.dumps(results)
        )]
    raise ValueError(f"Unknown tool: {name}")

# Run server
async def main():
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
```

#### 3. Basic Server Structure (TypeScript)

```typescript
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import {
  ListResourcesRequestSchema,
  ReadResourceRequestSchema,
  ListToolsRequestSchema,
  CallToolRequestSchema,
} from "@modelcontextprotocol/sdk/types.js";

const server = new Server(
  {
    name: "my-database-server",
    version: "1.0.0",
  },
  {
    capabilities: {
      resources: {},
      tools: {},
    },
  }
);

// Resources
server.setRequestHandler(ListResourcesRequestSchema, async () => {
  return {
    resources: [
      {
        uri: "postgres://table/users",
        name: "Users Table",
        mimeType: "application/json",
        description: "User records"
      }
    ]
  };
});

server.setRequestHandler(ReadResourceRequestSchema, async (request) => {
  const uri = request.params.uri;
  if (uri === "postgres://table/users") {
    const users = await fetchUsersFromDb();
    return {
      contents: [
        {
          uri,
          mimeType: "application/json",
          text: JSON.stringify(users)
        }
      ]
    };
  }
  throw new Error(`Unknown resource: ${uri}`);
});

// Tools
server.setRequestHandler(ListToolsRequestSchema, async () => {
  return {
    tools: [
      {
        name: "query_database",
        description: "Execute SQL query",
        inputSchema: {
          type: "object",
          properties: {
            sql: {
              type: "string",
              description: "SELECT query"
            }
          },
          required: ["sql"]
        }
      }
    ]
  };
});

server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args } = request.params;

  if (name === "query_database") {
    const results = await executeQuery(args.sql);
    return {
      content: [
        {
          type: "text",
          text: JSON.stringify(results)
        }
      ]
    };
  }

  throw new Error(`Unknown tool: ${name}`);
});

// Start server
const transport = new StdioServerTransport();
await server.connect(transport);
```

### Building an MCP Client

#### 1. Basic Client Structure (Python)

```python
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Create session
async def connect_to_server():
    server_params = StdioServerParameters(
        command="python",
        args=["server.py"],
        env=None
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            # Initialize
            await session.initialize()

            # List available resources
            resources = await session.list_resources()
            print(f"Available resources: {resources}")

            # Read a resource
            content = await session.read_resource("postgres://table/users")
            print(f"Resource content: {content}")

            # List tools
            tools = await session.list_tools()
            print(f"Available tools: {tools}")

            # Call a tool
            result = await session.call_tool("query_database", {
                "sql": "SELECT * FROM users LIMIT 5"
            })
            print(f"Tool result: {result}")

import asyncio
asyncio.run(connect_to_server())
```

### Configuring MCP Servers

#### Claude Desktop Configuration

**Location**:
- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
- Windows: `%APPDATA%\Claude\claude_desktop_config.json`

**Example Configuration**:

```json
{
  "mcpServers": {
    "postgres": {
      "command": "npx",
      "args": [
        "-y",
        "@modelcontextprotocol/server-postgres",
        "postgresql://user:pass@localhost:5432/dbname"
      ],
      "env": {
        "DATABASE_URL": "postgresql://user:pass@localhost:5432/dbname"
      }
    },
    "filesystem": {
      "command": "npx",
      "args": [
        "-y",
        "@modelcontextprotocol/server-filesystem",
        "/Users/username/Documents"
      ]
    },
    "custom-server": {
      "command": "python",
      "args": ["/path/to/server.py"],
      "env": {
        "API_KEY": "your-api-key"
      }
    }
  }
}
```

#### Claude Code CLI Configuration

**Adding Servers**:

```bash
# HTTP server
claude mcp add --transport http postgres https://mcp.example.com/postgres

# STDIO server
claude mcp add --transport stdio postgres -- npx -y @modelcontextprotocol/server-postgres "postgresql://..."

# With environment variables
claude mcp add --transport stdio --env API_KEY=abc123 myserver -- python server.py

# With specific scope
claude mcp add --transport http --scope project shared-db https://db.example.com/mcp
```

**Managing Servers**:

```bash
# List configured servers
claude mcp list

# Get server details
claude mcp get postgres

# Remove server
claude mcp remove postgres

# Check server status (within Claude Code)
/mcp
```

**Configuration Scopes**:
- `local` (default): Available only to you in current project
- `project`: Shared via `.mcp.json` file (checked into version control)
- `user`: Available to you across all projects

---

## Examples & Use Cases

### Example 1: PostgreSQL Query Server

**Server Implementation** (Python):

```python
from mcp.server import Server
import psycopg2
import json

app = Server("postgres-server")

# Database connection
def get_db():
    return psycopg2.connect(
        "postgresql://user:pass@localhost:5432/mydb"
    )

@app.list_tools()
async def list_tools():
    return [
        {
            "name": "execute_query",
            "description": "Execute read-only SQL query",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "SELECT query to execute"
                    }
                },
                "required": ["query"]
            }
        },
        {
            "name": "get_table_schema",
            "description": "Get schema for a table",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "table_name": {
                        "type": "string",
                        "description": "Name of the table"
                    }
                },
                "required": ["table_name"]
            }
        }
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict):
    conn = get_db()
    cur = conn.cursor()

    try:
        if name == "execute_query":
            # Validate query is SELECT only
            query = arguments["query"].strip().upper()
            if not query.startswith("SELECT"):
                return [{
                    "type": "text",
                    "text": "Error: Only SELECT queries allowed"
                }]

            cur.execute(arguments["query"])
            rows = cur.fetchall()
            columns = [desc[0] for desc in cur.description]

            results = [dict(zip(columns, row)) for row in rows]

            return [{
                "type": "text",
                "text": json.dumps(results, indent=2)
            }]

        elif name == "get_table_schema":
            table = arguments["table_name"]
            cur.execute("""
                SELECT column_name, data_type, is_nullable
                FROM information_schema.columns
                WHERE table_name = %s
                ORDER BY ordinal_position
            """, (table,))

            schema = cur.fetchall()
            return [{
                "type": "text",
                "text": json.dumps([
                    {
                        "column": row[0],
                        "type": row[1],
                        "nullable": row[2]
                    }
                    for row in schema
                ], indent=2)
            }]

    finally:
        cur.close()
        conn.close()
```

### Example 2: Database Resources

**Exposing Database Tables as Resources**:

```python
@app.list_resources()
async def list_resources():
    conn = get_db()
    cur = conn.cursor()

    # Get all tables
    cur.execute("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public'
    """)

    tables = cur.fetchall()

    return [
        {
            "uri": f"postgres://table/{table[0]}",
            "name": f"{table[0]} Table",
            "mimeType": "application/json",
            "description": f"All records from {table[0]}"
        }
        for table in tables
    ]

@app.read_resource()
async def read_resource(uri: str):
    # Parse URI: postgres://table/users
    if uri.startswith("postgres://table/"):
        table_name = uri.split("/")[-1]

        conn = get_db()
        cur = conn.cursor()

        # Validate table name (prevent SQL injection)
        cur.execute("""
            SELECT 1 FROM information_schema.tables
            WHERE table_name = %s
        """, (table_name,))

        if not cur.fetchone():
            raise ValueError(f"Table not found: {table_name}")

        # Fetch data
        cur.execute(f"SELECT * FROM {table_name} LIMIT 1000")
        rows = cur.fetchall()
        columns = [desc[0] for desc in cur.description]

        results = [dict(zip(columns, row)) for row in rows]

        return json.dumps(results, indent=2)

    raise ValueError(f"Unknown resource: {uri}")
```

### Example 3: SQL Query Prompt

**Creating Interactive SQL Helper**:

```python
@app.list_prompts()
async def list_prompts():
    return [
        {
            "name": "sql_help",
            "description": "Get help writing SQL queries",
            "arguments": [
                {
                    "name": "table",
                    "description": "Table name",
                    "required": True
                },
                {
                    "name": "task",
                    "description": "What you want to do",
                    "required": True
                }
            ]
        }
    ]

@app.get_prompt()
async def get_prompt(name: str, arguments: dict):
    if name == "sql_help":
        table = arguments["table"]
        task = arguments["task"]

        # Get table schema
        conn = get_db()
        cur = conn.cursor()
        cur.execute("""
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_name = %s
        """, (table,))

        schema = cur.fetchall()
        schema_text = "\n".join([
            f"  - {col[0]} ({col[1]})"
            for col in schema
        ])

        return {
            "description": f"SQL help for {table}",
            "messages": [
                {
                    "role": "user",
                    "content": {
                        "type": "text",
                        "text": f"""Help me write a SQL query for the {table} table.

Table Schema:
{schema_text}

Task: {task}

Please provide:
1. The SQL query
2. Explanation of what it does
3. Any important considerations"""
                    }
                }
            ]
        }
```

### Example 4: Database Connection via Elicitation

**Requesting Database Credentials Securely**:

```python
# In server initialization
async def ensure_connection():
    if not has_database_credentials():
        # Request credentials via URL mode (secure)
        response = await session.create_elicitation({
            "mode": "url",
            "elicitationId": str(uuid.uuid4()),
            "url": "https://myapp.com/connect/database",
            "message": "Please connect your database to continue"
        })

        if response["action"] != "accept":
            raise Exception("Database connection required")

        # Wait for credentials to be set via OAuth flow
        # (credentials stored server-side, not exposed to client)
```

### Example 5: Task-Augmented Bulk Operation

**Long-Running Data Import**:

```python
@app.call_tool()
async def call_tool(name: str, arguments: dict, task: dict = None):
    if name == "bulk_import":
        if not task:
            raise ValueError("This tool requires task augmentation")

        file_path = arguments["file_path"]

        # Return task immediately
        task_id = str(uuid.uuid4())

        # Start background processing
        asyncio.create_task(process_import(task_id, file_path))

        return {
            "task": {
                "taskId": task_id,
                "status": "working",
                "createdAt": datetime.now().isoformat(),
                "ttl": 3600000,
                "pollInterval": 2000
            }
        }

async def process_import(task_id: str, file_path: str):
    total_rows = count_rows(file_path)

    for i, row in enumerate(read_csv(file_path)):
        # Import row
        import_row(row)

        # Send progress
        await send_progress(
            task_id,
            progress=i,
            total=total_rows,
            message=f"Imported {i}/{total_rows} rows"
        )

    # Mark complete
    await complete_task(task_id, {
        "content": [{
            "type": "text",
            "text": f"Successfully imported {total_rows} rows"
        }],
        "isError": False
    })
```

---

## PostgreSQL Integration Patterns

### Pattern 1: Read-Only Query Server

**Use Case**: Natural language SQL queries with safety constraints

**Architecture**:
```
User → LLM → MCP Client → PostgreSQL Server → Database (read-only user)
```

**Implementation**:

```python
# server.py
from mcp.server import Server
import psycopg2

app = Server("postgres-readonly")

# Use read-only database user
DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "myapp",
    "user": "readonly_user",
    "password": "secure_password"
}

@app.list_tools()
async def list_tools():
    return [
        {
            "name": "query_table",
            "description": "Query database table with natural language",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "table": {"type": "string"},
                    "conditions": {"type": "string"},
                    "limit": {
                        "type": "number",
                        "default": 100,
                        "maximum": 1000
                    }
                },
                "required": ["table"]
            }
        },
        {
            "name": "get_schema",
            "description": "Get database schema",
            "inputSchema": {
                "type": "object",
                "properties": {}
            }
        }
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict):
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()

    try:
        if name == "query_table":
            # Build safe query
            table = arguments["table"]
            limit = min(arguments.get("limit", 100), 1000)

            # Validate table exists
            cur.execute("""
                SELECT 1 FROM information_schema.tables
                WHERE table_name = %s AND table_schema = 'public'
            """, (table,))

            if not cur.fetchone():
                return error_response(f"Table '{table}' not found")

            # Build WHERE clause if conditions provided
            where_clause = ""
            if "conditions" in arguments:
                # Note: In production, parse and validate conditions
                # or use a safe query builder
                where_clause = f" WHERE {arguments['conditions']}"

            # Execute query (LIMIT prevents large result sets)
            query = f"SELECT * FROM {table}{where_clause} LIMIT {limit}"
            cur.execute(query)

            rows = cur.fetchall()
            columns = [desc[0] for desc in cur.description]

            return success_response([
                dict(zip(columns, row)) for row in rows
            ])

        elif name == "get_schema":
            cur.execute("""
                SELECT
                    t.table_name,
                    json_agg(
                        json_build_object(
                            'column', c.column_name,
                            'type', c.data_type,
                            'nullable', c.is_nullable
                        )
                    ) as columns
                FROM information_schema.tables t
                JOIN information_schema.columns c
                    ON t.table_name = c.table_name
                WHERE t.table_schema = 'public'
                GROUP BY t.table_name
                ORDER BY t.table_name
            """)

            return success_response(dict(cur.fetchall()))

    finally:
        cur.close()
        conn.close()
```

**Configuration** (claude_desktop_config.json):

```json
{
  "mcpServers": {
    "postgres-readonly": {
      "command": "python",
      "args": ["/path/to/server.py"],
      "env": {
        "DB_HOST": "localhost",
        "DB_PORT": "5432",
        "DB_NAME": "myapp",
        "DB_USER": "readonly_user",
        "DB_PASSWORD": "secure_password"
      }
    }
  }
}
```

### Pattern 2: Full Database Access with User Authorization

**Use Case**: Authenticated users can read/write their own data

**Architecture**:
```
User → LLM → MCP Client (with OAuth token) → PostgreSQL Server → Database (with row-level security)
```

**Database Setup**:

```sql
-- Enable row-level security
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE invoices ENABLE ROW LEVEL SECURITY;

-- Create policy: users can only see their own data
CREATE POLICY user_isolation_policy ON users
    USING (id = current_setting('app.current_user_id')::int);

CREATE POLICY invoice_isolation_policy ON invoices
    USING (user_id = current_setting('app.current_user_id')::int);
```

**Server Implementation**:

```python
from mcp.server import Server
import psycopg2
from functools import wraps

app = Server("postgres-authorized")

# Middleware to extract user from OAuth token
def require_auth(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        # Get user ID from OAuth token (via authorization context)
        user_id = get_user_from_token()
        if not user_id:
            raise ValueError("Authentication required")

        # Store in context for query execution
        kwargs['user_id'] = user_id
        return await func(*args, **kwargs)
    return wrapper

def get_connection(user_id: int):
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor()

    # Set user context for row-level security
    cur.execute("SET app.current_user_id = %s", (user_id,))

    return conn, cur

@app.call_tool()
@require_auth
async def call_tool(name: str, arguments: dict, user_id: int):
    conn, cur = get_connection(user_id)

    try:
        if name == "get_my_invoices":
            # Row-level security ensures user only sees their data
            cur.execute("""
                SELECT id, amount, date, status
                FROM invoices
                ORDER BY date DESC
                LIMIT 100
            """)

            rows = cur.fetchall()
            return success_response([
                {
                    "id": row[0],
                    "amount": row[1],
                    "date": row[2].isoformat(),
                    "status": row[3]
                }
                for row in rows
            ])

        elif name == "create_invoice":
            amount = arguments["amount"]
            description = arguments.get("description", "")

            cur.execute("""
                INSERT INTO invoices (user_id, amount, description, date)
                VALUES (%s, %s, %s, CURRENT_DATE)
                RETURNING id
            """, (user_id, amount, description))

            conn.commit()
            invoice_id = cur.fetchone()[0]

            return success_response({
                "id": invoice_id,
                "message": "Invoice created successfully"
            })

    finally:
        cur.close()
        conn.close()
```

### Pattern 3: Database as MCP Resource

**Use Case**: Expose database tables as browsable resources

**Implementation**:

```python
@app.list_resources()
async def list_resources():
    """List all tables as resources"""
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        SELECT table_name,
               obj_description((table_schema||'.'||table_name)::regclass) as description
        FROM information_schema.tables
        WHERE table_schema = 'public'
        ORDER BY table_name
    """)

    tables = cur.fetchall()

    resources = []
    for table_name, description in tables:
        resources.append({
            "uri": f"postgres://table/{table_name}",
            "name": f"{table_name.title()} Table",
            "description": description or f"Records from {table_name}",
            "mimeType": "application/json"
        })

        # Also add schema as separate resource
        resources.append({
            "uri": f"postgres://schema/{table_name}",
            "name": f"{table_name.title()} Schema",
            "description": f"Schema definition for {table_name}",
            "mimeType": "application/json"
        })

    cur.close()
    conn.close()

    return resources

@app.read_resource()
async def read_resource(uri: str):
    """Read table data or schema"""
    conn = get_db()
    cur = conn.cursor()

    try:
        if uri.startswith("postgres://table/"):
            table_name = uri.split("/")[-1]

            # Fetch recent records
            cur.execute(f"""
                SELECT * FROM {table_name}
                ORDER BY id DESC
                LIMIT 100
            """)

            rows = cur.fetchall()
            columns = [desc[0] for desc in cur.description]

            data = [dict(zip(columns, row)) for row in rows]

            return json.dumps({
                "table": table_name,
                "row_count": len(data),
                "data": data
            }, indent=2, default=str)

        elif uri.startswith("postgres://schema/"):
            table_name = uri.split("/")[-1]

            cur.execute("""
                SELECT
                    column_name,
                    data_type,
                    is_nullable,
                    column_default,
                    character_maximum_length
                FROM information_schema.columns
                WHERE table_name = %s
                ORDER BY ordinal_position
            """, (table_name,))

            schema = cur.fetchall()

            return json.dumps({
                "table": table_name,
                "columns": [
                    {
                        "name": row[0],
                        "type": row[1],
                        "nullable": row[2] == "YES",
                        "default": row[3],
                        "max_length": row[4]
                    }
                    for row in schema
                ]
            }, indent=2)

    finally:
        cur.close()
        conn.close()
```

### Pattern 4: Subscription to Database Changes

**Use Case**: Real-time updates when database changes

**Implementation** (using PostgreSQL NOTIFY/LISTEN):

```python
import asyncpg
import asyncio

app = Server("postgres-subscriptions")

# Track subscriptions
subscriptions = {}

@app.subscribe_resource()
async def subscribe_resource(uri: str, session):
    """Subscribe to table changes"""
    if uri.startswith("postgres://table/"):
        table_name = uri.split("/")[-1]

        # Start listening for PostgreSQL notifications
        conn = await asyncpg.connect(**DB_CONFIG)

        async def listen_for_changes():
            await conn.add_listener(f"table_{table_name}_changed",
                                   lambda *args: notify_subscribers(uri))

        asyncio.create_task(listen_for_changes())

        subscriptions[uri] = conn

async def notify_subscribers(uri: str):
    """Notify all subscribers of a resource update"""
    await send_notification({
        "method": "notifications/resources/updated",
        "params": {
            "uri": uri
        }
    })
```

**Database Trigger** (to emit notifications):

```sql
-- Create trigger function
CREATE OR REPLACE FUNCTION notify_table_change()
RETURNS TRIGGER AS $$
BEGIN
    PERFORM pg_notify(
        'table_' || TG_TABLE_NAME || '_changed',
        row_to_json(NEW)::text
    );
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Attach to tables
CREATE TRIGGER users_changed
AFTER INSERT OR UPDATE OR DELETE ON users
FOR EACH ROW EXECUTE FUNCTION notify_table_change();
```

### Pattern 5: Natural Language to SQL with Safety

**Use Case**: Convert user questions to safe SQL queries

**Implementation**:

```python
@app.call_tool()
async def call_tool(name: str, arguments: dict):
    if name == "ask_database":
        question = arguments["question"]

        # Use LLM sampling to convert question to SQL
        schema_context = get_database_schema()

        response = await session.create_message({
            "messages": [
                {
                    "role": "user",
                    "content": f"""Convert this question to a safe SQL query:

Question: {question}

Database Schema:
{schema_context}

Requirements:
1. Only generate SELECT queries (no INSERT/UPDATE/DELETE)
2. Always include LIMIT clause (max 1000)
3. Use parameterized queries for any values
4. Return JSON with: query, parameters, explanation"""
                }
            ],
            "maxTokens": 500
        })

        # Parse LLM response
        sql_info = json.loads(response["content"]["text"])

        # Validate query is SELECT only
        if not sql_info["query"].strip().upper().startswith("SELECT"):
            return error_response("Only SELECT queries allowed")

        # Execute query
        conn = get_db()
        cur = conn.cursor()

        cur.execute(sql_info["query"], sql_info.get("parameters", []))
        rows = cur.fetchall()
        columns = [desc[0] for desc in cur.description]

        results = [dict(zip(columns, row)) for row in rows]

        return success_response({
            "question": question,
            "sql": sql_info["query"],
            "explanation": sql_info["explanation"],
            "results": results,
            "row_count": len(results)
        })
```

### Best Practices Summary

1. **Security**:
   - Always use parameterized queries
   - Implement row-level security in database
   - Use read-only users when possible
   - Validate all inputs
   - Never expose credentials in client

2. **Performance**:
   - Always use LIMIT clauses
   - Implement pagination for large result sets
   - Use connection pooling
   - Add database indexes for common queries
   - Set query timeouts

3. **User Experience**:
   - Provide clear error messages
   - Show query execution progress
   - Expose schema information
   - Include helpful prompts for common tasks
   - Support natural language queries

4. **Reliability**:
   - Handle connection failures gracefully
   - Implement retry logic
   - Log all database operations
   - Monitor query performance
   - Use tasks for long-running operations

---

## Conclusion

This document provides comprehensive coverage of the Model Context Protocol (MCP) for implementing LLM-PostgreSQL integration. Key takeaways:

### For Your PostgreSQL Integration

1. **Server Implementation**: Use Python MCP SDK to build PostgreSQL server
2. **Tools**: Expose `query_database`, `get_schema`, `insert_record` tools
3. **Resources**: Expose tables as readable resources
4. **Security**: Use row-level security, OAuth 2.1, and input validation
5. **Natural Language**: Use sampling to convert questions to SQL

### Next Steps

1. Review [Example Servers](#examples--use-cases) for PostgreSQL patterns
2. Implement basic server with read-only queries
3. Add authentication with OAuth 2.1
4. Implement row-level security
5. Add natural language query conversion
6. Test with Claude Desktop or Claude Code CLI

### Additional Resources

- **MCP Specification**: https://spec.modelcontextprotocol.io/
- **Python SDK**: `pip install mcp`
- **TypeScript SDK**: `npm install @modelcontextprotocol/sdk`
- **Example Servers**: https://github.com/modelcontextprotocol/servers
- **PostgreSQL Server Reference**: https://github.com/modelcontextprotocol/servers/tree/main/src/postgres

---

**Last Updated**: Based on MCP Protocol Revision 2025-11-25
**Maintained By**: Consolidated from official MCP documentation
**Purpose**: Enable LLM-PostgreSQL integration via MCP in Chilean invoice processing application
