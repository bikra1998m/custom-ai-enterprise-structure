export interface ApiResponse<T> {
  success: boolean;
  message?: string;
  data: T;
  timestamp?: string;
  error?: string;
}

export interface SpringPage<T> {
  content: T[];
  totalElements: number;
  totalPages: number;
  number: number;
  size: number;
}

export interface AuthPayload {
  token: string;
  username: string;
  role: string;
  tokenType?: string | null;
}

export interface AuthSession {
  token: string;
  username: string;
  role: string;
}

export interface LoginRequest {
  username: string;
  password: string;
}

export interface RegisterRequest {
  username: string;
  email: string;
  password: string;
}

export interface ChatRequest {
  message: string;
  sessionId?: string;
  temperature?: number;
  maxTokens?: number;
  topK?: number;
  detailed?: boolean;
  stream?: boolean;
}

export interface ChatSource {
  documentId?: string;
  documentName: string;
  chunkIndex: number;
  relevanceScore: number;
  content: string;
}

export interface ChatResponse {
  response: string;
  sources: ChatSource[];
  sessionId: string;
  tokensUsed: number;
  responseTimeMs: number;
}

export interface DocumentRecord {
  id: string;
  userId: string;
  filename: string;
  originalFilename: string;
  fileType: string;
  fileSize: number;
  contentHash: string;
  storagePath: string;
  status: string;
  chunkCount: number;
  createdAt: string;
  updatedAt: string;
  processedAt?: string | null;
  errorMessage?: string | null;
  metadata?: Record<string, unknown> | null;
}

export interface TrainingRequest {
  url: string;
  depth: number;
  maxPages: number;
  includePaths?: string[];
  excludePaths?: string[];
}

export interface TrainingJob {
  id: string;
  userId: string;
  jobType: string;
  sourceUrl: string;
  status: string;
  progress: number;
  documentsProcessed: number;
  chunksCreated: number;
  errorMessage?: string | null;
  createdAt: string;
  updatedAt: string;
  startedAt?: string | null;
  completedAt?: string | null;
  metadata?: Record<string, unknown> | null;
}

export interface AdminStats {
  totalUsers: number;
  blockedUsers?: number;
  totalDocuments: number;
  pendingDocuments: number;
  processingDocuments: number;
  totalTrainingJobs: number;
  runningJobs: number;
  totalChatMessages?: number;
}

export interface AdminUserSummary {
  id: string;
  username: string;
  email: string;
  role: string;
  active: boolean;
  chatBlocked: boolean;
  createdAt: string;
  updatedAt: string;
  documentCount: number;
  trainingJobCount: number;
  chatHistoryCount: number;
}

export interface AdminUserDetail extends AdminUserSummary {
  recentDocuments: DocumentRecord[];
  recentTrainingJobs: TrainingJob[];
}

