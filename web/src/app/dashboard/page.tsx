'use client';

import { useQuery } from '@tanstack/react-query';
import { pipelineApi, leadsApi } from '@/lib/api';

export default function DashboardPage() {
  const { data: pipeline, isLoading: pipelineLoading } = useQuery({
    queryKey: ['pipeline-summary'],
    queryFn: pipelineApi.summary,
  });

  const { data: topLeads, isLoading: leadsLoading } = useQuery({
    queryKey: ['top-leads'],
    queryFn: () => leadsApi.list({ limit: 5, sort: 'score_desc' }),
  });

  if (pipelineLoading || leadsLoading) {
    return <div className="text-center py-8">Loading dashboard...</div>;
  }

  return (
    <div>
      <h1 className="text-2xl font-bold text-slate-900 mb-6">Dashboard</h1>

      {/* Pipeline Overview */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
        <div className="bg-white rounded-lg shadow p-4">
          <div className="text-3xl font-bold text-primary-600">{pipeline?.total || 0}</div>
          <div className="text-sm text-slate-500">Total Leads</div>
        </div>
        <div className="bg-white rounded-lg shadow p-4">
          <div className="text-3xl font-bold text-blue-600">{pipeline?.new || 0}</div>
          <div className="text-sm text-slate-500">New</div>
        </div>
        <div className="bg-white rounded-lg shadow p-4">
          <div className="text-3xl font-bold text-purple-600">{pipeline?.qualified || 0}</div>
          <div className="text-sm text-slate-500">Qualified</div>
        </div>
        <div className="bg-white rounded-lg shadow p-4">
          <div className="text-3xl font-bold text-green-600">{pipeline?.won || 0}</div>
          <div className="text-sm text-slate-500">Won</div>
        </div>
      </div>

      {/* Pipeline Breakdown */}
      <div className="bg-white rounded-lg shadow p-6 mb-8">
        <h2 className="text-lg font-semibold mb-4">Pipeline Breakdown</h2>
        <div className="space-y-3">
          {pipeline && Object.entries(pipeline)
            .filter(([key]) => key !== 'total')
            .map(([stage, count]) => (
              <div key={stage} className="flex items-center">
                <div className="w-24 text-sm text-slate-600 capitalize">{stage}</div>
                <div className="flex-1 h-4 bg-slate-100 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-primary-500"
                    style={{ width: `${pipeline.total > 0 ? (count / pipeline.total) * 100 : 0}%` }}
                  />
                </div>
                <div className="w-12 text-right text-sm font-medium">{count}</div>
              </div>
            ))}
        </div>
      </div>

      {/* Top Leads */}
      <div className="bg-white rounded-lg shadow p-6">
        <h2 className="text-lg font-semibold mb-4">Top Scoring Leads</h2>
        {topLeads && topLeads.data.length > 0 ? (
          <div className="space-y-3">
            {topLeads.data.map((lead) => (
              <div key={lead.id} className="flex items-center justify-between p-3 bg-slate-50 rounded">
                <div>
                  <div className="font-medium">{lead.company_name}</div>
                  <div className="text-sm text-slate-500">{lead.vertical || 'No vertical'}</div>
                </div>
                <div className="text-2xl font-bold text-primary-600">{lead.current_score}</div>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-slate-500">No leads yet. Import some leads to get started.</p>
        )}
      </div>
    </div>
  );
}
