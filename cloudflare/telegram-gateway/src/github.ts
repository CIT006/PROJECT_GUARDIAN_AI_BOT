import { Env } from "./types";
import { sanitizeText, truncateText } from "./security";

export interface RepoSummary {
  name: string;
  description: string;
  defaultBranch: string;
  recentCommits: string[];
  openIssues: string[];
  recentWorkflows: string[];
}

export class GitHubClient {
  private env: Env;
  private apiBase: string = "https://api.github.com";

  constructor(env: Env) {
    this.env = env;
  }

  private getHeaders(): HeadersInit {
    const headers: Record<string, string> = {
      "Accept": "application/vnd.github.v3+json",
      "User-Agent": "ProjectGuardianAI-Worker/1.0",
    };
    if (this.env.GITHUB_TOKEN) {
      headers["Authorization"] = `token ${this.env.GITHUB_TOKEN.trim()}`;
    }
    return headers;
  }

  async fetchRepoSummary(ownerRepo: string): Promise<RepoSummary | null> {
    try {
      // 1. Fetch repo
      const repoResp = await fetch(`${this.apiBase}/repos/${ownerRepo}`, {
        headers: this.getHeaders(),
      });
      if (!repoResp.ok) return null;
      const repoData: any = await repoResp.json();

      // 2. Fetch commits (limit 5)
      const commitsResp = await fetch(`${this.apiBase}/repos/${ownerRepo}/commits?per_page=5`, {
        headers: this.getHeaders(),
      });
      const commitsData: any[] = commitsResp.ok ? await commitsResp.json() : [];
      const commits = (Array.isArray(commitsData) ? commitsData : []).map((c: any) => {
        const sha = (c.sha || "").slice(0, 7);
        const msg = (c.commit?.message || "").split("\n")[0];
        const author = c.commit?.author?.name || "Unknown";
        return `[${sha}] ${author}: ${truncateText(sanitizeText(msg), 120)}`;
      });

      // 3. Fetch open issues (limit 5)
      const issuesResp = await fetch(`${this.apiBase}/repos/${ownerRepo}/issues?state=open&per_page=5`, {
        headers: this.getHeaders(),
      });
      const issuesData: any[] = issuesResp.ok ? await issuesResp.json() : [];
      const issues = (Array.isArray(issuesData) ? issuesData : []).map((i: any) => {
        const isPR = "pull_request" in i ? "(PR)" : "(Issue)";
        return `#${i.number} ${isPR}: ${truncateText(sanitizeText(i.title || ""), 100)}`;
      });

      // 4. Fetch recent workflow runs (limit 3)
      const runsResp = await fetch(`${this.apiBase}/repos/${ownerRepo}/actions/runs?per_page=3`, {
        headers: this.getHeaders(),
      });
      const runsData: any = runsResp.ok ? await runsResp.json() : { workflow_runs: [] };
      const workflows = ((runsData.workflow_runs as any[]) || []).map((w: any) => {
        return `Workflow '${w.name}' (${w.head_branch}): status=${w.status}, conclusion=${w.conclusion || "running"}`;
      });

      return {
        name: ownerRepo,
        description: sanitizeText(repoData.description || "No description"),
        defaultBranch: repoData.default_branch || "main",
        recentCommits: commits,
        openIssues: issues,
        recentWorkflows: workflows,
      };
    } catch {
      return null;
    }
  }

  formatContextPrompt(summary: RepoSummary): string {
    return (
      `<project_metadata>\n` +
      `Repository: ${summary.name}\n` +
      `Description: ${summary.description}\n` +
      `Default Branch: ${summary.defaultBranch}\n\n` +
      `Recent Commits:\n` +
      summary.recentCommits.map((c) => `- ${c}`).join("\n") +
      `\n\nOpen Issues & PRs:\n` +
      (summary.openIssues.length ? summary.openIssues.map((i) => `- ${i}`).join("\n") : "- None") +
      `\n\nRecent CI Workflows:\n` +
      (summary.recentWorkflows.length ? summary.recentWorkflows.map((w) => `- ${w}`).join("\n") : "- None configured") +
      `\n</project_metadata>`
    );
  }
}
