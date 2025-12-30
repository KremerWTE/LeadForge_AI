import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Types
export interface Lead {
  id: string;
  company_name: string;
  domain: string | null;
  vertical: string | null;
  current_score: number;
  stage: string;
  last_touch_at: string | null;
  created_at: string;
  tags: string[];
}

export interface LeadDetail extends Lead {
  sub_vertical: string | null;
  primary_contact_name: string | null;
  primary_contact_email: string | null;
  primary_contact_phone: string | null;
  employee_count_range: string | null;
  headquarters_location: string | null;
  description: string | null;
  notes: string | null;
  score_updated_at: string | null;
  source_id: string | null;
  owner_id: string | null;
  updated_at: string;
  score_breakdown: ScoreReason[];
}

export interface ScoreReason {
  code: string;
  points: number;
  explanation: string;
}

export interface LeadList {
  data: Lead[];
  total: number;
  page: number;
  pages: number;
  limit: number;
}

export interface PipelineSummary {
  new: number;
  contacted: number;
  qualified: number;
  proposal: number;
  negotiation: number;
  won: number;
  lost: number;
  archived: number;
  total: number;
}

export interface GeneratedPage {
  id: string;
  lead_id: string;
  slug: string;
  content: PageContent;
  status: string;
  version: number;
  generated_at: string;
  published_at: string | null;
  public_url: string | null;
}

export interface PageContent {
  headline: string;
  diagnosis: string;
  quick_wins: { title: string; description: string }[];
  case_study_teaser?: {
    industry: string;
    outcome: string;
    note: string;
  };
  cta_text: string;
  faqs: { question: string; answer: string }[];
}

// API functions
export const leadsApi = {
  list: async (params?: {
    page?: number;
    limit?: number;
    score_min?: number;
    score_max?: number;
    stage?: string;
    vertical?: string;
    sort?: string;
  }): Promise<LeadList> => {
    const response = await api.get('/leads', { params });
    return response.data;
  },

  get: async (id: string): Promise<LeadDetail> => {
    const response = await api.get(`/leads/${id}`);
    return response.data;
  },

  create: async (data: Partial<Lead>): Promise<Lead> => {
    const response = await api.post('/leads', data);
    return response.data;
  },

  update: async (id: string, data: Partial<Lead>): Promise<Lead> => {
    const response = await api.patch(`/leads/${id}`, data);
    return response.data;
  },

  updateStage: async (id: string, stage: string, notes?: string): Promise<Lead> => {
    const response = await api.patch(`/leads/${id}/stage`, { stage, notes });
    return response.data;
  },

  triggerScoring: async (id: string): Promise<void> => {
    await api.post(`/leads/${id}/score`);
  },

  delete: async (id: string): Promise<void> => {
    await api.delete(`/leads/${id}`);
  },
};

export const pagesApi = {
  get: async (leadId: string): Promise<GeneratedPage> => {
    const response = await api.get(`/leads/${leadId}/page`);
    return response.data;
  },

  generate: async (leadId: string, forceRegenerate = false): Promise<GeneratedPage> => {
    const response = await api.post(`/leads/${leadId}/page`, { force_regenerate: forceRegenerate });
    return response.data;
  },

  publish: async (leadId: string): Promise<GeneratedPage> => {
    const response = await api.post(`/leads/${leadId}/page/publish`);
    return response.data;
  },
};

export const pipelineApi = {
  summary: async (): Promise<PipelineSummary> => {
    const response = await api.get('/pipeline/summary');
    return response.data;
  },
};

export const importApi = {
  csv: async (file: File, sourceName: string): Promise<{ imported: number; total_rows: number }> => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('source_name', sourceName);

    const response = await api.post('/import/csv', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  },
};

// ============================================================================
// DISCOVERY API
// ============================================================================

export interface SearchParameters {
  industries?: string[];
  min_employees?: number;
  max_employees?: number;
  min_revenue?: number;
  max_revenue?: number;
  headquarters_states?: string[];
  keywords?: string[];
  must_have_website?: boolean;
}

export interface DiscoverySearchCreate {
  name: string;
  description?: string;
  parameters: SearchParameters;
  max_results: number;
  auto_enrich_leadership: boolean;
}

export interface DiscoverySearch {
  id: string;
  name: string;
  description: string | null;
  parameters: SearchParameters;
  max_results: number;
  auto_enrich_leadership: boolean;
  status: string;
  last_run_at: string | null;
  results_count: number;
  created_at: string;
  total_found: number;
  good_count: number;
  potential_count: number;
  bad_count: number;
  unrated_count: number;
  converted_count: number;
  cto_cio_count: number;
}

export interface LeadershipContact {
  id: string;
  full_name: string;
  title: string;
  is_cto: boolean;
  is_cio: boolean;
  is_ceo: boolean;
  linkedin_url: string | null;
  email: string | null;
  confidence_score: number | null;
}

export interface DiscoveredCompany {
  id: string;
  search_id: string;
  company_name: string;
  domain: string | null;
  industry: string | null;
  sub_industry: string | null;
  description: string | null;
  employee_count: number | null;
  employee_range: string | null;
  revenue_amount: number | null;
  revenue_range: string | null;
  headquarters_city: string | null;
  headquarters_state: string | null;
  headquarters_country: string | null;
  founded_year: number | null;
  is_public: boolean;
  stock_ticker: string | null;
  website_exists: boolean | null;
  has_leadership_page: boolean | null;
  rating: string;
  rating_notes: string | null;
  converted_to_lead_id: string | null;
  discovered_at: string;
  enriched_at: string | null;
  data_source: string;
  leadership_contacts: LeadershipContact[];
}

export const discoveryApi = {
  listSearches: async (): Promise<DiscoverySearch[]> => {
    const response = await api.get('/discovery/searches');
    return response.data;
  },

  createSearch: async (data: DiscoverySearchCreate): Promise<DiscoverySearch> => {
    const response = await api.post('/discovery/searches', data);
    return response.data;
  },

  getSearch: async (searchId: string): Promise<DiscoverySearch> => {
    const response = await api.get(`/discovery/searches/${searchId}`);
    return response.data;
  },

  listCompanies: async (
    searchId: string,
    params?: { rating?: string; has_cto_cio?: boolean }
  ): Promise<DiscoveredCompany[]> => {
    const response = await api.get(`/discovery/searches/${searchId}/companies`, { params });
    return response.data;
  },

  rateCompany: async (companyId: string, rating: string, notes?: string): Promise<DiscoveredCompany> => {
    const response = await api.patch(`/discovery/companies/${companyId}/rating`, { rating, notes });
    return response.data;
  },

  convertToLead: async (companyId: string): Promise<Lead> => {
    const response = await api.post(`/discovery/companies/${companyId}/convert`);
    return response.data;
  },

  bulkConvert: async (companyIds: string[]): Promise<{ converted: number; lead_ids: string[] }> => {
    const response = await api.post('/discovery/companies/bulk-convert', companyIds);
    return response.data;
  },

  enrichCompany: async (companyId: string): Promise<void> => {
    await api.post(`/discovery/companies/${companyId}/enrich`);
  },
};

// ============================================================================
// COMMUNICATION TRACKING API
// ============================================================================

export interface Contact {
  id: string;
  lead_id: string;
  full_name: string;
  first_name: string | null;
  last_name: string | null;
  title: string | null;
  email: string | null;
  phone: string | null;
  linkedin_url: string | null;
  is_primary: boolean;
  is_decision_maker: boolean;
  department: string | null;
  contact_preference: string;
  best_time_to_contact: string | null;
  last_contacted_at: string | null;
  total_touches: number;
  total_responses: number;
  notes: string | null;
  created_at: string;
}

export interface CommunicationLog {
  id: string;
  lead_id: string;
  contact_id: string | null;
  direction: 'outbound' | 'inbound';
  channel: 'email' | 'call' | 'linkedin' | 'meeting' | 'other';
  subject: string | null;
  body: string | null;
  summary: string | null;
  email_from: string | null;
  email_to: string | null;
  call_duration_seconds: number | null;
  call_outcome: string | null;
  meeting_location: string | null;
  meeting_duration_minutes: number | null;
  awaiting_response: boolean;
  response_received: boolean;
  response_received_at: string | null;
  response_sentiment: string | null;
  ai_summary: string | null;
  ai_next_steps: string | null;
  occurred_at: string;
  created_at: string;
}

export interface Task {
  id: string;
  lead_id: string | null;
  contact_id: string | null;
  title: string;
  description: string | null;
  task_type: string;
  due_date: string;
  due_time: string | null;
  priority: 'low' | 'medium' | 'high' | 'urgent';
  status: 'pending' | 'completed' | 'skipped' | 'overdue';
  reminder_at: string | null;
  completed_at: string | null;
  completion_notes: string | null;
  assigned_to: string | null;
  created_at: string;
  lead_company_name: string | null;
}

export interface EmailTemplate {
  id: string;
  name: string;
  description: string | null;
  category: string | null;
  subject_template: string;
  body_template: string;
  available_variables: string[];
  is_active: boolean;
  times_used: number;
  avg_response_rate: number | null;
  created_at: string;
}

export interface CadenceCheck {
  can_contact: boolean;
  reason: string | null;
  next_contact_date: string | null;
  touches_this_week: number;
  touches_this_month: number;
  days_since_last_contact: number | null;
}

export interface CommunicationSummary {
  lead_id: string;
  total_communications: number;
  total_emails_sent: number;
  total_emails_received: number;
  total_calls: number;
  total_meetings: number;
  emails_awaiting_response: number;
  response_rate: number | null;
  first_contact_at: string | null;
  last_outbound_at: string | null;
  last_inbound_at: string | null;
  next_follow_up_date: string | null;
  days_since_last_contact: number | null;
  is_in_cooling_period: boolean;
  is_overdue_for_contact: boolean;
  is_going_cold: boolean;
  engagement_score: number;
}

export interface ActivityItem {
  id: string;
  activity_type: 'communication' | 'stage_change' | 'task';
  sub_type: string;
  direction: string | null;
  title: string;
  description: string | null;
  occurred_at: string;
  created_by: string | null;
}

export interface ActivityTimeline {
  lead_id: string;
  activities: ActivityItem[];
  total_count: number;
}

export const communicationApi = {
  // Contacts
  createContact: async (data: Partial<Contact> & { lead_id: string; full_name: string }): Promise<Contact> => {
    const response = await api.post('/communication/contacts', data);
    return response.data;
  },

  getContact: async (contactId: string): Promise<Contact> => {
    const response = await api.get(`/communication/contacts/${contactId}`);
    return response.data;
  },

  updateContact: async (contactId: string, data: Partial<Contact>): Promise<Contact> => {
    const response = await api.patch(`/communication/contacts/${contactId}`, data);
    return response.data;
  },

  deleteContact: async (contactId: string): Promise<void> => {
    await api.delete(`/communication/contacts/${contactId}`);
  },

  listLeadContacts: async (leadId: string): Promise<Contact[]> => {
    const response = await api.get(`/communication/leads/${leadId}/contacts`);
    return response.data;
  },

  // Communications
  logCommunication: async (data: {
    lead_id: string;
    direction: 'outbound' | 'inbound';
    channel: string;
    subject?: string;
    body?: string;
    summary?: string;
    occurred_at: string;
    contact_id?: string;
    email_from?: string;
    email_to?: string;
    call_duration_seconds?: number;
    call_outcome?: string;
    meeting_location?: string;
    meeting_duration_minutes?: number;
    awaiting_response?: boolean;
  }): Promise<CommunicationLog> => {
    const response = await api.post('/communication/log', data);
    return response.data;
  },

  updateCommunication: async (commId: string, data: Partial<CommunicationLog>): Promise<CommunicationLog> => {
    const response = await api.patch(`/communication/log/${commId}`, data);
    return response.data;
  },

  listLeadCommunications: async (
    leadId: string,
    params?: { channel?: string; direction?: string; limit?: number }
  ): Promise<CommunicationLog[]> => {
    const response = await api.get(`/communication/leads/${leadId}/communications`, { params });
    return response.data;
  },

  // Tasks
  createTask: async (data: {
    title: string;
    task_type: string;
    due_date: string;
    lead_id?: string;
    contact_id?: string;
    description?: string;
    priority?: string;
  }): Promise<Task> => {
    const response = await api.post('/communication/tasks', data);
    return response.data;
  },

  listTasks: async (params?: {
    status?: string;
    priority?: string;
    due_before?: string;
    due_after?: string;
    lead_id?: string;
  }): Promise<Task[]> => {
    const response = await api.get('/communication/tasks', { params });
    return response.data;
  },

  getTasksDueToday: async (): Promise<Task[]> => {
    const response = await api.get('/communication/tasks/due-today');
    return response.data;
  },

  getOverdueTasks: async (): Promise<Task[]> => {
    const response = await api.get('/communication/tasks/overdue');
    return response.data;
  },

  updateTask: async (taskId: string, data: Partial<Task>): Promise<Task> => {
    const response = await api.patch(`/communication/tasks/${taskId}`, data);
    return response.data;
  },

  completeTask: async (taskId: string, notes?: string): Promise<Task> => {
    const response = await api.post(`/communication/tasks/${taskId}/complete`, {
      completion_notes: notes,
    });
    return response.data;
  },

  deleteTask: async (taskId: string): Promise<void> => {
    await api.delete(`/communication/tasks/${taskId}`);
  },

  // Email Templates
  listTemplates: async (category?: string): Promise<EmailTemplate[]> => {
    const response = await api.get('/communication/templates', {
      params: { category, active_only: true },
    });
    return response.data;
  },

  renderTemplate: async (templateId: string, variables: Record<string, string>): Promise<{ subject: string; body: string }> => {
    const response = await api.post('/communication/templates/render', {
      template_id: templateId,
      variables,
    });
    return response.data;
  },

  // Cadence & Summary
  checkCadence: async (leadId: string): Promise<CadenceCheck> => {
    const response = await api.get(`/communication/leads/${leadId}/cadence-check`);
    return response.data;
  },

  getSummary: async (leadId: string): Promise<CommunicationSummary> => {
    const response = await api.get(`/communication/leads/${leadId}/summary`);
    return response.data;
  },

  // Timeline
  getTimeline: async (leadId: string, limit?: number): Promise<ActivityTimeline> => {
    const response = await api.get(`/communication/leads/${leadId}/timeline`, {
      params: { limit },
    });
    return response.data;
  },

  // Quick Actions
  quickLogEmail: async (
    leadId: string,
    data: { subject: string; body: string; to_email: string; contact_id?: string }
  ): Promise<{ communication_id: string; follow_up_task_created: boolean }> => {
    const response = await api.post(`/communication/leads/${leadId}/quick-email`, null, {
      params: data,
    });
    return response.data;
  },

  quickLogCall: async (
    leadId: string,
    data: { outcome: string; duration_seconds?: number; notes?: string; contact_id?: string }
  ): Promise<{ communication_id: string; outcome: string }> => {
    const response = await api.post(`/communication/leads/${leadId}/quick-call`, null, {
      params: data,
    });
    return response.data;
  },
};

export default api;
