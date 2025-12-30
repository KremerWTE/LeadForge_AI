'use client';

import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useParams, useRouter } from 'next/navigation';
import {
  leadsApi, pagesApi, communicationApi,
  LeadDetail, GeneratedPage, CommunicationLog, Task, Contact, CadenceCheck, ActivityItem
} from '@/lib/api';
import clsx from 'clsx';

function ScoreBreakdown({ breakdown }: { breakdown: LeadDetail['score_breakdown'] }) {
  if (!breakdown || breakdown.length === 0) {
    return (
      <div className="text-slate-500 text-sm">
        No scoring data available. Trigger a score calculation to see breakdown.
      </div>
    );
  }

  return (
    <div className="space-y-2">
      {breakdown.map((reason, idx) => (
        <div key={idx} className="flex justify-between items-center p-2 bg-slate-50 rounded">
          <span className="text-sm text-slate-700">{reason.explanation}</span>
          <span className="text-sm font-medium text-primary-600">+{reason.points}</span>
        </div>
      ))}
    </div>
  );
}

function PagePreview({ page }: { page: GeneratedPage }) {
  return (
    <div className="space-y-4">
      <h3 className="text-xl font-bold">{page.content.headline}</h3>
      <p className="text-slate-600">{page.content.diagnosis}</p>

      <div>
        <h4 className="font-medium mb-2">Quick Wins</h4>
        <ul className="space-y-2">
          {page.content.quick_wins.map((win, idx) => (
            <li key={idx} className="bg-green-50 p-3 rounded">
              <strong>{win.title}</strong>
              <p className="text-sm text-slate-600">{win.description}</p>
            </li>
          ))}
        </ul>
      </div>

      <div className="bg-primary-600 text-white px-4 py-2 rounded text-center">
        {page.content.cta_text}
      </div>

      <div>
        <h4 className="font-medium mb-2">FAQs</h4>
        {page.content.faqs.map((faq, idx) => (
          <details key={idx} className="mb-2">
            <summary className="cursor-pointer font-medium">{faq.question}</summary>
            <p className="text-sm text-slate-600 mt-1 ml-4">{faq.answer}</p>
          </details>
        ))}
      </div>

      {page.public_url && (
        <a
          href={page.public_url}
          target="_blank"
          rel="noopener noreferrer"
          className="block text-center text-primary-600 hover:underline"
        >
          View Public Page
        </a>
      )}
    </div>
  );
}

// Communication Tracking Components
function CadenceStatus({ cadence }: { cadence: CadenceCheck }) {
  return (
    <div className={clsx(
      'p-3 rounded-lg mb-4',
      cadence.can_contact ? 'bg-green-50 border border-green-200' : 'bg-yellow-50 border border-yellow-200'
    )}>
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="text-lg">{cadence.can_contact ? '✅' : '⏳'}</span>
          <span className="font-medium">
            {cadence.can_contact ? 'OK to Contact' : 'In Cooling Period'}
          </span>
        </div>
        <div className="text-sm text-slate-600">
          {cadence.days_since_last_contact !== null && (
            <span>{cadence.days_since_last_contact} days since last contact</span>
          )}
        </div>
      </div>
      {cadence.reason && (
        <p className="text-sm text-yellow-700 mt-1">{cadence.reason}</p>
      )}
      {cadence.next_contact_date && (
        <p className="text-sm text-slate-600 mt-1">
          Next contact: {new Date(cadence.next_contact_date).toLocaleDateString()}
        </p>
      )}
    </div>
  );
}

function ActivityIcon({ type, subType }: { type: string; subType: string }) {
  const icons: Record<string, Record<string, string>> = {
    communication: {
      email: '✉️',
      call: '📞',
      linkedin: '💼',
      meeting: '📅',
      other: '💬',
    },
    task: {
      follow_up: '↩️',
      call: '📞',
      email: '✉️',
      meeting: '📅',
      research: '🔍',
      other: '📋',
    },
    stage_change: {
      default: '🔄',
    },
  };

  return <span>{icons[type]?.[subType] || icons[type]?.['default'] || '📌'}</span>;
}

function QuickLogForm({ leadId, onSuccess }: { leadId: string; onSuccess: () => void }) {
  const [logType, setLogType] = useState<'email' | 'call' | 'meeting' | null>(null);
  const [formData, setFormData] = useState({
    subject: '',
    body: '',
    to_email: '',
    call_outcome: 'connected',
    call_notes: '',
    meeting_notes: '',
  });

  const logEmailMutation = useMutation({
    mutationFn: () => communicationApi.quickLogEmail(leadId, {
      subject: formData.subject,
      body: formData.body,
      to_email: formData.to_email,
    }),
    onSuccess: () => {
      setLogType(null);
      setFormData({ subject: '', body: '', to_email: '', call_outcome: 'connected', call_notes: '', meeting_notes: '' });
      onSuccess();
    },
  });

  const logCallMutation = useMutation({
    mutationFn: () => communicationApi.quickLogCall(leadId, {
      outcome: formData.call_outcome,
      notes: formData.call_notes,
    }),
    onSuccess: () => {
      setLogType(null);
      setFormData({ subject: '', body: '', to_email: '', call_outcome: 'connected', call_notes: '', meeting_notes: '' });
      onSuccess();
    },
  });

  const logMeetingMutation = useMutation({
    mutationFn: () => communicationApi.logCommunication({
      lead_id: leadId,
      direction: 'outbound',
      channel: 'meeting',
      summary: formData.meeting_notes,
      occurred_at: new Date().toISOString(),
    }),
    onSuccess: () => {
      setLogType(null);
      setFormData({ subject: '', body: '', to_email: '', call_outcome: 'connected', call_notes: '', meeting_notes: '' });
      onSuccess();
    },
  });

  if (!logType) {
    return (
      <div className="flex gap-2 mb-4">
        <button
          onClick={() => setLogType('email')}
          className="px-4 py-2 bg-blue-50 text-blue-700 rounded-lg hover:bg-blue-100 flex items-center gap-2"
        >
          <span>✉️</span> Log Email
        </button>
        <button
          onClick={() => setLogType('call')}
          className="px-4 py-2 bg-green-50 text-green-700 rounded-lg hover:bg-green-100 flex items-center gap-2"
        >
          <span>📞</span> Log Call
        </button>
        <button
          onClick={() => setLogType('meeting')}
          className="px-4 py-2 bg-purple-50 text-purple-700 rounded-lg hover:bg-purple-100 flex items-center gap-2"
        >
          <span>📅</span> Log Meeting
        </button>
      </div>
    );
  }

  return (
    <div className="bg-slate-50 p-4 rounded-lg mb-4">
      <div className="flex justify-between items-center mb-3">
        <h4 className="font-medium">
          Log {logType.charAt(0).toUpperCase() + logType.slice(1)}
        </h4>
        <button onClick={() => setLogType(null)} className="text-slate-500 hover:text-slate-700">
          Cancel
        </button>
      </div>

      {logType === 'email' && (
        <div className="space-y-3">
          <input
            type="email"
            placeholder="To email"
            value={formData.to_email}
            onChange={(e) => setFormData({ ...formData, to_email: e.target.value })}
            className="w-full border rounded px-3 py-2"
          />
          <input
            type="text"
            placeholder="Subject"
            value={formData.subject}
            onChange={(e) => setFormData({ ...formData, subject: e.target.value })}
            className="w-full border rounded px-3 py-2"
          />
          <textarea
            placeholder="Email body (optional)"
            value={formData.body}
            onChange={(e) => setFormData({ ...formData, body: e.target.value })}
            className="w-full border rounded px-3 py-2"
            rows={3}
          />
          <button
            onClick={() => logEmailMutation.mutate()}
            disabled={logEmailMutation.isPending || !formData.subject || !formData.to_email}
            className="px-4 py-2 bg-primary-600 text-white rounded hover:bg-primary-700 disabled:opacity-50"
          >
            {logEmailMutation.isPending ? 'Logging...' : 'Log Email + Create Follow-up'}
          </button>
        </div>
      )}

      {logType === 'call' && (
        <div className="space-y-3">
          <select
            value={formData.call_outcome}
            onChange={(e) => setFormData({ ...formData, call_outcome: e.target.value })}
            className="w-full border rounded px-3 py-2"
          >
            <option value="connected">Connected - Spoke with them</option>
            <option value="voicemail">Left Voicemail</option>
            <option value="no_answer">No Answer</option>
            <option value="busy">Busy / Call Back</option>
          </select>
          <textarea
            placeholder="Call notes"
            value={formData.call_notes}
            onChange={(e) => setFormData({ ...formData, call_notes: e.target.value })}
            className="w-full border rounded px-3 py-2"
            rows={2}
          />
          <button
            onClick={() => logCallMutation.mutate()}
            disabled={logCallMutation.isPending}
            className="px-4 py-2 bg-primary-600 text-white rounded hover:bg-primary-700 disabled:opacity-50"
          >
            {logCallMutation.isPending ? 'Logging...' : 'Log Call'}
          </button>
        </div>
      )}

      {logType === 'meeting' && (
        <div className="space-y-3">
          <textarea
            placeholder="Meeting notes"
            value={formData.meeting_notes}
            onChange={(e) => setFormData({ ...formData, meeting_notes: e.target.value })}
            className="w-full border rounded px-3 py-2"
            rows={3}
          />
          <button
            onClick={() => logMeetingMutation.mutate()}
            disabled={logMeetingMutation.isPending}
            className="px-4 py-2 bg-primary-600 text-white rounded hover:bg-primary-700 disabled:opacity-50"
          >
            {logMeetingMutation.isPending ? 'Logging...' : 'Log Meeting'}
          </button>
        </div>
      )}
    </div>
  );
}

function Timeline({ activities }: { activities: ActivityItem[] }) {
  if (activities.length === 0) {
    return (
      <div className="text-center py-8 text-slate-500">
        No activity yet. Log your first communication above.
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {activities.map((activity) => (
        <div key={activity.id} className="flex gap-4 p-3 border-l-2 border-slate-200 hover:bg-slate-50">
          <div className="text-xl">
            <ActivityIcon type={activity.activity_type} subType={activity.sub_type} />
          </div>
          <div className="flex-1">
            <div className="flex justify-between items-start">
              <div>
                <span className="font-medium">{activity.title}</span>
                {activity.direction && (
                  <span className={clsx(
                    'ml-2 text-xs px-2 py-0.5 rounded',
                    activity.direction === 'outbound' ? 'bg-blue-100 text-blue-700' : 'bg-green-100 text-green-700'
                  )}>
                    {activity.direction}
                  </span>
                )}
              </div>
              <span className="text-sm text-slate-500">
                {new Date(activity.occurred_at).toLocaleDateString()}
              </span>
            </div>
            {activity.description && (
              <p className="text-sm text-slate-600 mt-1">{activity.description}</p>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}

export default function LeadDetailPage() {
  const params = useParams();
  const router = useRouter();
  const queryClient = useQueryClient();
  const leadId = params.id as string;

  const [activeTab, setActiveTab] = useState<'overview' | 'page' | 'outreach'>('overview');

  const { data: lead, isLoading: leadLoading } = useQuery({
    queryKey: ['lead', leadId],
    queryFn: () => leadsApi.get(leadId),
  });

  const { data: page, isLoading: pageLoading } = useQuery({
    queryKey: ['page', leadId],
    queryFn: () => pagesApi.get(leadId),
    retry: false,
  });

  // Communication tracking queries
  const { data: cadence } = useQuery({
    queryKey: ['cadence', leadId],
    queryFn: () => communicationApi.checkCadence(leadId),
    enabled: activeTab === 'outreach',
  });

  const { data: timeline } = useQuery({
    queryKey: ['timeline', leadId],
    queryFn: () => communicationApi.getTimeline(leadId),
    enabled: activeTab === 'outreach',
  });

  const invalidateCommunication = () => {
    queryClient.invalidateQueries({ queryKey: ['cadence', leadId] });
    queryClient.invalidateQueries({ queryKey: ['timeline', leadId] });
  };

  const scoreMutation = useMutation({
    mutationFn: () => leadsApi.triggerScoring(leadId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['lead', leadId] }),
  });

  const generatePageMutation = useMutation({
    mutationFn: (forceRegenerate: boolean) => pagesApi.generate(leadId, forceRegenerate),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['page', leadId] }),
  });

  const publishPageMutation = useMutation({
    mutationFn: () => pagesApi.publish(leadId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['page', leadId] }),
  });

  const stageMutation = useMutation({
    mutationFn: (stage: string) => leadsApi.updateStage(leadId, stage),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['lead', leadId] }),
  });

  if (leadLoading) {
    return <div className="text-center py-8">Loading...</div>;
  }

  if (!lead) {
    return <div className="text-center py-8 text-red-600">Lead not found</div>;
  }

  const stages = ['new', 'contacted', 'qualified', 'proposal', 'negotiation', 'won', 'lost'];

  return (
    <div>
      {/* Header */}
      <div className="bg-white rounded-lg shadow p-6 mb-6">
        <div className="flex justify-between items-start">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">{lead.company_name}</h1>
            <p className="text-slate-600">{lead.domain || 'No domain'}</p>
            {lead.vertical && (
              <span className="inline-block mt-2 px-2 py-1 bg-slate-100 rounded text-sm">
                {lead.vertical}
              </span>
            )}
          </div>
          <div className="text-right">
            <div className="text-4xl font-bold text-primary-600">{lead.current_score}</div>
            <div className="text-sm text-slate-500">Score</div>
          </div>
        </div>

        {/* Stage selector */}
        <div className="mt-6">
          <label className="block text-sm font-medium text-slate-700 mb-2">Pipeline Stage</label>
          <div className="flex gap-2 flex-wrap">
            {stages.map((stage) => (
              <button
                key={stage}
                onClick={() => stageMutation.mutate(stage)}
                disabled={stageMutation.isPending}
                className={clsx(
                  'px-3 py-1 rounded-full text-sm transition',
                  lead.stage === stage
                    ? 'bg-primary-600 text-white'
                    : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                )}
              >
                {stage.charAt(0).toUpperCase() + stage.slice(1)}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="bg-white rounded-lg shadow">
        <div className="border-b">
          <nav className="flex">
            {(['overview', 'page', 'outreach'] as const).map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={clsx(
                  'px-6 py-3 text-sm font-medium border-b-2 transition',
                  activeTab === tab
                    ? 'border-primary-600 text-primary-600'
                    : 'border-transparent text-slate-500 hover:text-slate-700'
                )}
              >
                {tab.charAt(0).toUpperCase() + tab.slice(1)}
              </button>
            ))}
          </nav>
        </div>

        <div className="p-6">
          {activeTab === 'overview' && (
            <div className="space-y-6">
              {/* Contact Info */}
              {(lead.primary_contact_name || lead.primary_contact_email) && (
                <div>
                  <h3 className="font-medium mb-2">Contact</h3>
                  <p>{lead.primary_contact_name}</p>
                  <p className="text-slate-600">{lead.primary_contact_email}</p>
                  {lead.primary_contact_phone && (
                    <p className="text-slate-600">{lead.primary_contact_phone}</p>
                  )}
                </div>
              )}

              {/* Score Breakdown */}
              <div>
                <div className="flex justify-between items-center mb-2">
                  <h3 className="font-medium">Score Breakdown</h3>
                  <button
                    onClick={() => scoreMutation.mutate()}
                    disabled={scoreMutation.isPending}
                    className="text-sm text-primary-600 hover:underline"
                  >
                    {scoreMutation.isPending ? 'Calculating...' : 'Recalculate'}
                  </button>
                </div>
                <ScoreBreakdown breakdown={lead.score_breakdown} />
              </div>

              {/* Notes */}
              {lead.notes && (
                <div>
                  <h3 className="font-medium mb-2">Notes</h3>
                  <p className="text-slate-600 whitespace-pre-wrap">{lead.notes}</p>
                </div>
              )}
            </div>
          )}

          {activeTab === 'page' && (
            <div>
              {pageLoading ? (
                <div>Loading page...</div>
              ) : page ? (
                <div>
                  <div className="flex justify-between items-center mb-4">
                    <div>
                      <span className={clsx(
                        'px-2 py-1 rounded text-sm',
                        page.status === 'published' ? 'bg-green-100 text-green-800' : 'bg-yellow-100 text-yellow-800'
                      )}>
                        {page.status}
                      </span>
                      <span className="ml-2 text-sm text-slate-500">v{page.version}</span>
                    </div>
                    <div className="flex gap-2">
                      <button
                        onClick={() => generatePageMutation.mutate(true)}
                        disabled={generatePageMutation.isPending}
                        className="px-3 py-1 border rounded text-sm hover:bg-slate-50"
                      >
                        {generatePageMutation.isPending ? 'Generating...' : 'Regenerate'}
                      </button>
                      {page.status !== 'published' && (
                        <button
                          onClick={() => publishPageMutation.mutate()}
                          disabled={publishPageMutation.isPending}
                          className="px-3 py-1 bg-green-600 text-white rounded text-sm hover:bg-green-700"
                        >
                          {publishPageMutation.isPending ? 'Publishing...' : 'Publish'}
                        </button>
                      )}
                    </div>
                  </div>
                  <PagePreview page={page} />
                </div>
              ) : (
                <div className="text-center py-8">
                  <p className="text-slate-600 mb-4">No page generated yet</p>
                  <button
                    onClick={() => generatePageMutation.mutate(false)}
                    disabled={generatePageMutation.isPending}
                    className="px-4 py-2 bg-primary-600 text-white rounded hover:bg-primary-700"
                  >
                    {generatePageMutation.isPending ? 'Generating...' : 'Generate Page'}
                  </button>
                </div>
              )}
            </div>
          )}

          {activeTab === 'outreach' && (
            <div>
              {/* Cadence Status */}
              {cadence && <CadenceStatus cadence={cadence} />}

              {/* Quick Log Actions */}
              <QuickLogForm leadId={leadId} onSuccess={invalidateCommunication} />

              {/* Activity Timeline */}
              <div className="mt-6">
                <h3 className="font-medium mb-4">Activity Timeline</h3>
                <Timeline activities={timeline?.activities || []} />
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
