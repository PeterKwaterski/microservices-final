import { API_BASE } from "../config";
import type { ConnectionListResponse, ProviderName } from "../types/accounts";
import type {
  BriefingLatest,
  McpCatalogItem,
  McpConnection,
  MemoryFactsResponse,
  Workflow,
  WorkflowListResponse,
} from "../types/workflows";
import type {
  DraftDetailResponse,
  DraftResponse,
  DraftSendOverrides,
  DraftSendStatusResponse,
  EmailListResponse,
  SendDraftResponse,
  ThreadResponse,
} from "../types/email";

export class GatewayError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export type GatewayClient = ReturnType<typeof createGatewayClient>;

export function createGatewayClient(getToken: () => Promise<string>) {
  async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const token = await getToken();
    const headers = new Headers(init.headers);
    headers.set("Authorization", `Bearer ${token}`);
    if (init.body && !headers.has("Content-Type")) {
      headers.set("Content-Type", "application/json");
    }
    const response = await fetch(`${API_BASE}${path}`, { ...init, headers });
    if (!response.ok) {
      const text = await response.text();
      let detail = text;
      try {
        const json = JSON.parse(text) as { detail?: string };
        if (json.detail) detail = json.detail;
      } catch {
        /* plain text */
      }
      throw new GatewayError(response.status, detail || response.statusText);
    }
    if (response.status === 204) return undefined as T;
    return response.json() as Promise<T>;
  }

  return {
    listEmails(params: {
      page?: number;
      page_size?: number;
      folder?: string | null;
      folder_semantic?: string | null;
      mailbox_email?: string | null;
      query?: string | null;
    }) {
      const search = new URLSearchParams();
      search.set("page", String(params.page ?? 1));
      search.set("page_size", String(params.page_size ?? 20));
      if (params.folder) search.set("folder", params.folder);
      if (params.folder_semantic) search.set("folder_semantic", params.folder_semantic);
      if (params.mailbox_email) search.set("mailbox_email", params.mailbox_email);
      if (params.query) search.set("query", params.query);
      return request<EmailListResponse>(`/emails/?${search}`);
    },

    getThread(emailId: string) {
      return request<ThreadResponse>(`/emails/${emailId}/thread`);
    },

    createDraft(threadId: string) {
      return request<DraftResponse>("/emails/drafts", {
        method: "POST",
        body: JSON.stringify({ thread_id: threadId }),
      });
    },

    getDraft(draftId: string) {
      return request<DraftDetailResponse>(`/emails/drafts/${draftId}`);
    },

    getDraftByThread(threadId: string) {
      const search = new URLSearchParams({ thread_id: threadId });
      return request<DraftDetailResponse>(`/emails/drafts/by-thread?${search}`);
    },

    sendDraft(draftId: string, overrides?: DraftSendOverrides | null) {
      const hasOverrides = overrides && Object.values(overrides).some(v => v !== undefined && v !== "");
      return request<SendDraftResponse>(`/emails/drafts/${draftId}/send`, {
        method: "POST",
        body: hasOverrides ? JSON.stringify(overrides) : undefined,
      });
    },

    getDraftSendStatus(draftId: string) {
      return request<DraftSendStatusResponse>(`/emails/drafts/${draftId}/send-status`);
    },

    listAccounts() {
      return request<ConnectionListResponse>("/accounts");
    },

    disconnectAccount(mailboxEmail: string) {
      return request<unknown>(`/accounts/${encodeURIComponent(mailboxEmail)}`, {
        method: "DELETE",
      });
    },

    listTeamsChats() {
      return request<{ items: Array<{ chat_id: string; topic?: string }> }>("/teams/chats");
    },

    listTeamsMessages(params: {
      page?: number;
      page_size?: number;
      chat_id?: string;
      agent_status?: string;
    }) {
      const search = new URLSearchParams();
      search.set("page", String(params.page ?? 1));
      search.set("page_size", String(params.page_size ?? 30));
      if (params.chat_id) search.set("chat_id", params.chat_id);
      if (params.agent_status) search.set("agent_status", params.agent_status);
      return request<{
        items: Array<{
          message_id: string;
          chat_id: string;
          from_address?: string;
          body_text: string;
          agent_status: string;
        }>;
        total: number;
      }>(`/teams/messages?${search}`);
    },

    listGithubRepos() {
      return request<{ items: Array<{ owner: string; repo: string }> }>("/connections/github/repos");
    },

    browseGithubRepos(q = "") {
      const search = new URLSearchParams();
      if (q) search.set("q", q);
      const suffix = search.toString() ? `?${search}` : "";
      return request<{
        items: Array<{
          owner: string;
          repo: string;
          repo_id?: number;
          full_name: string;
          private: boolean;
        }>;
      }>(`/github/repos/browse${suffix}`);
    },

    setGithubRepos(repos: Array<{ owner: string; repo: string; repo_id?: number }>) {
      return request<unknown>("/connections/github/repos", {
        method: "PUT",
        body: JSON.stringify({ repos }),
      });
    },

    listWorkflows() {
      return request<WorkflowListResponse>("/workflows");
    },

    createWorkflow(body: Record<string, unknown>) {
      return request<Workflow>("/workflows", { method: "POST", body: JSON.stringify(body) });
    },

    updateWorkflow(id: string, body: Record<string, unknown>) {
      return request<Workflow>(`/workflows/${id}`, { method: "PATCH", body: JSON.stringify(body) });
    },

    deleteWorkflow(id: string) {
      return request<void>(`/workflows/${id}`, { method: "DELETE" });
    },

    compileWorkflow(id: string) {
      return request<Workflow>(`/workflows/${id}/compile`, { method: "POST" });
    },

    runWorkflow(id: string, body: Record<string, unknown> = {}) {
      return request<{ status: string }>(`/workflows/${id}/run`, {
        method: "POST",
        body: JSON.stringify(body),
      });
    },

    listMcpCatalog() {
      return request<McpCatalogItem[]>("/integrations/mcp/catalog");
    },

    listMcpConnections() {
      return request<McpConnection[]>("/integrations/mcp");
    },

    createMcpConnection(body: Record<string, unknown>) {
      return request<McpConnection>("/integrations/mcp", {
        method: "POST",
        body: JSON.stringify(body),
      });
    },

    deleteMcpConnection(id: string) {
      return request<void>(`/integrations/mcp/${id}`, { method: "DELETE" });
    },

    testMcpConnection(id: string) {
      return request<{ tools: unknown[] }>(`/integrations/mcp/${id}/test`, { method: "POST" });
    },

    getLatestBriefing() {
      return request<BriefingLatest>("/briefing/latest");
    },

    listMemoryFacts(page = 1, page_size = 50) {
      const search = new URLSearchParams({ page: String(page), page_size: String(page_size) });
      return request<MemoryFactsResponse>(`/memory/facts?${search}`);
    },

    deactivateMemoryFact(id: string) {
      return request<void>(`/memory/facts/${id}/deactivate`, { method: "POST" });
    },

    memoryCommand(instruction: string) {
      return request<{ message: string }>("/memory/command", {
        method: "POST",
        body: JSON.stringify({ instruction }),
      });
    },

    async startProviderAuthorize(provider: ProviderName) {
      const token = await getToken();
      const response = await fetch(`${API_BASE}/accounts/${provider}/authorize`, {
        headers: { Authorization: `Bearer ${token}` },
        redirect: "manual",
      });
      if (response.status === 302 || response.status === 0) {
        const location = response.headers.get("Location");
        if (location) {
          window.location.href = location;
          return;
        }
      }
      if (!response.ok) {
        const text = await response.text();
        throw new GatewayError(response.status, text || "Failed to start OAuth");
      }
      throw new GatewayError(502, "Provider authorize did not return a redirect");
    },
  };
}