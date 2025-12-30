'use client';

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { leadsApi, pipelineApi, Lead } from '@/lib/api';
import Link from 'next/link';
import clsx from 'clsx';

const stages = [
  { id: 'new', label: 'New', color: 'bg-blue-500' },
  { id: 'contacted', label: 'Contacted', color: 'bg-purple-500' },
  { id: 'qualified', label: 'Qualified', color: 'bg-indigo-500' },
  { id: 'proposal', label: 'Proposal', color: 'bg-orange-500' },
  { id: 'negotiation', label: 'Negotiation', color: 'bg-yellow-500' },
  { id: 'won', label: 'Won', color: 'bg-green-500' },
  { id: 'lost', label: 'Lost', color: 'bg-red-500' },
];

function LeadCard({ lead, onStageChange }: { lead: Lead; onStageChange: (stage: string) => void }) {
  return (
    <div className="bg-white rounded shadow p-3 mb-2">
      <Link href={`/leads/${lead.id}`} className="font-medium text-slate-900 hover:text-primary-600">
        {lead.company_name}
      </Link>
      <div className="text-sm text-slate-500">{lead.domain || 'No domain'}</div>
      <div className="flex justify-between items-center mt-2">
        <span className={clsx(
          'text-xs px-2 py-0.5 rounded-full',
          lead.current_score >= 70 ? 'bg-green-100 text-green-800' :
          lead.current_score >= 40 ? 'bg-yellow-100 text-yellow-800' :
          'bg-gray-100 text-gray-600'
        )}>
          Score: {lead.current_score}
        </span>
        <select
          value={lead.stage}
          onChange={(e) => onStageChange(e.target.value)}
          className="text-xs border rounded px-1 py-0.5"
        >
          {stages.map((s) => (
            <option key={s.id} value={s.id}>{s.label}</option>
          ))}
        </select>
      </div>
    </div>
  );
}

export default function PipelinePage() {
  const queryClient = useQueryClient();

  const { data: summary } = useQuery({
    queryKey: ['pipeline-summary'],
    queryFn: pipelineApi.summary,
  });

  // Fetch leads for each stage
  const stageQueries = stages.map((stage) =>
    useQuery({
      queryKey: ['leads', 'stage', stage.id],
      queryFn: () => leadsApi.list({ stage: stage.id, limit: 50 }),
    })
  );

  const stageMutation = useMutation({
    mutationFn: ({ leadId, stage }: { leadId: string; stage: string }) =>
      leadsApi.updateStage(leadId, stage),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['leads'] });
      queryClient.invalidateQueries({ queryKey: ['pipeline-summary'] });
    },
  });

  return (
    <div>
      <h1 className="text-2xl font-bold text-slate-900 mb-6">Pipeline</h1>

      <div className="overflow-x-auto">
        <div className="flex gap-4 min-w-max pb-4">
          {stages.map((stage, idx) => {
            const query = stageQueries[idx];
            const count = summary?.[stage.id as keyof typeof summary] || 0;

            return (
              <div key={stage.id} className="w-72 flex-shrink-0">
                {/* Column Header */}
                <div className={clsx('rounded-t-lg p-3 text-white', stage.color)}>
                  <div className="flex justify-between items-center">
                    <span className="font-medium">{stage.label}</span>
                    <span className="bg-white/20 px-2 py-0.5 rounded-full text-sm">
                      {count}
                    </span>
                  </div>
                </div>

                {/* Column Content */}
                <div className="bg-slate-100 rounded-b-lg p-2 min-h-[400px]">
                  {query.isLoading ? (
                    <div className="text-center text-slate-500 py-4">Loading...</div>
                  ) : query.data?.data.length === 0 ? (
                    <div className="text-center text-slate-400 py-4 text-sm">
                      No leads in this stage
                    </div>
                  ) : (
                    query.data?.data.map((lead) => (
                      <LeadCard
                        key={lead.id}
                        lead={lead}
                        onStageChange={(newStage) =>
                          stageMutation.mutate({ leadId: lead.id, stage: newStage })
                        }
                      />
                    ))
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
