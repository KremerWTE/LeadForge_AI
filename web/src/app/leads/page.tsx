'use client';

import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import Link from 'next/link';
import { leadsApi, Lead } from '@/lib/api';
import clsx from 'clsx';

function ScoreBadge({ score }: { score: number }) {
  const colorClass = score >= 70 ? 'score-high' : score >= 40 ? 'score-medium' : 'score-low';
  return (
    <span className={clsx('px-2 py-1 rounded-full text-sm font-medium', colorClass)}>
      {score}
    </span>
  );
}

function StageBadge({ stage }: { stage: string }) {
  return (
    <span className={clsx('px-2 py-1 rounded-full text-xs font-medium', `stage-${stage}`)}>
      {stage.charAt(0).toUpperCase() + stage.slice(1)}
    </span>
  );
}

export default function LeadsPage() {
  const [page, setPage] = useState(1);
  const [filters, setFilters] = useState({
    stage: '',
    sort: 'score_desc',
  });

  const { data, isLoading, error } = useQuery({
    queryKey: ['leads', page, filters],
    queryFn: () => leadsApi.list({ page, limit: 25, ...filters }),
  });

  if (isLoading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="text-slate-500">Loading leads...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-red-50 text-red-700 p-4 rounded-lg">
        Error loading leads. Please try again.
      </div>
    );
  }

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-2xl font-bold text-slate-900">Leads</h1>
        <Link
          href="/leads/import"
          className="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition"
        >
          Import CSV
        </Link>
      </div>

      {/* Filters */}
      <div className="bg-white rounded-lg shadow p-4 mb-6">
        <div className="flex gap-4">
          <select
            value={filters.stage}
            onChange={(e) => setFilters({ ...filters, stage: e.target.value })}
            className="border rounded-lg px-3 py-2"
          >
            <option value="">All Stages</option>
            <option value="new">New</option>
            <option value="contacted">Contacted</option>
            <option value="qualified">Qualified</option>
            <option value="proposal">Proposal</option>
            <option value="won">Won</option>
            <option value="lost">Lost</option>
          </select>

          <select
            value={filters.sort}
            onChange={(e) => setFilters({ ...filters, sort: e.target.value })}
            className="border rounded-lg px-3 py-2"
          >
            <option value="score_desc">Score (High to Low)</option>
            <option value="score_asc">Score (Low to High)</option>
            <option value="created_desc">Newest First</option>
            <option value="touched_desc">Recently Touched</option>
          </select>
        </div>
      </div>

      {/* Lead Table */}
      <div className="bg-white rounded-lg shadow overflow-hidden">
        <table className="min-w-full divide-y divide-slate-200">
          <thead className="bg-slate-50">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wider">
                Company
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wider">
                Domain
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wider">
                Vertical
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wider">
                Score
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wider">
                Stage
              </th>
              <th className="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase tracking-wider">
                Actions
              </th>
            </tr>
          </thead>
          <tbody className="bg-white divide-y divide-slate-200">
            {data?.data.map((lead: Lead) => (
              <tr key={lead.id} className="hover:bg-slate-50">
                <td className="px-6 py-4 whitespace-nowrap">
                  <Link
                    href={`/leads/${lead.id}`}
                    className="text-primary-600 hover:text-primary-800 font-medium"
                  >
                    {lead.company_name}
                  </Link>
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-slate-600">
                  {lead.domain || '-'}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-slate-600">
                  {lead.vertical || '-'}
                </td>
                <td className="px-6 py-4 whitespace-nowrap">
                  <ScoreBadge score={lead.current_score} />
                </td>
                <td className="px-6 py-4 whitespace-nowrap">
                  <StageBadge stage={lead.stage} />
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm">
                  <Link
                    href={`/leads/${lead.id}`}
                    className="text-primary-600 hover:text-primary-800"
                  >
                    View
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>

        {/* Pagination */}
        {data && data.pages > 1 && (
          <div className="bg-slate-50 px-6 py-3 flex items-center justify-between">
            <div className="text-sm text-slate-600">
              Showing {((page - 1) * 25) + 1} to {Math.min(page * 25, data.total)} of {data.total} leads
            </div>
            <div className="flex gap-2">
              <button
                onClick={() => setPage(Math.max(1, page - 1))}
                disabled={page === 1}
                className="px-3 py-1 border rounded disabled:opacity-50"
              >
                Previous
              </button>
              <button
                onClick={() => setPage(Math.min(data.pages, page + 1))}
                disabled={page === data.pages}
                className="px-3 py-1 border rounded disabled:opacity-50"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
