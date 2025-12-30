'use client';

import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import Link from 'next/link';
import { discoveryApi, DiscoverySearch } from '@/lib/api';
import clsx from 'clsx';

const industries = [
  'Technology',
  'Healthcare',
  'Financial Services',
  'Manufacturing',
  'Retail',
  'Construction',
  'Logistics',
  'Real Estate',
  'Energy',
  'Media & Entertainment',
  'Sprinter Van Services',
  'Churches & Religious Organizations',
];

const usStates = [
  'CA', 'TX', 'NY', 'FL', 'IL', 'PA', 'OH', 'GA', 'NC', 'MI',
  'NJ', 'VA', 'WA', 'AZ', 'MA', 'TN', 'IN', 'MO', 'MD', 'WI',
  'CO', 'MN', 'SC', 'AL', 'LA', 'KY', 'OR', 'OK', 'CT', 'UT',
];

function StatusBadge({ status }: { status: string }) {
  const colors: Record<string, string> = {
    pending: 'bg-yellow-100 text-yellow-800',
    running: 'bg-blue-100 text-blue-800',
    completed: 'bg-green-100 text-green-800',
    failed: 'bg-red-100 text-red-800',
  };

  return (
    <span className={clsx('px-2 py-1 rounded-full text-xs font-medium', colors[status] || 'bg-gray-100')}>
      {status}
    </span>
  );
}

export default function DiscoveryPage() {
  const queryClient = useQueryClient();
  const [showForm, setShowForm] = useState(false);
  const [formData, setFormData] = useState({
    name: '',
    industries: [] as string[],
    min_employees: '',
    max_employees: '',
    min_revenue: '',
    max_revenue: '',
    headquarters_states: [] as string[],
    keywords: '',
    max_results: '50',
    auto_enrich_leadership: true,
  });

  const { data: searches, isLoading } = useQuery({
    queryKey: ['discovery-searches'],
    queryFn: discoveryApi.listSearches,
  });

  const createMutation = useMutation({
    mutationFn: discoveryApi.createSearch,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['discovery-searches'] });
      setShowForm(false);
      setFormData({
        name: '',
        industries: [],
        min_employees: '',
        max_employees: '',
        min_revenue: '',
        max_revenue: '',
        headquarters_states: [],
        keywords: '',
        max_results: '50',
        auto_enrich_leadership: true,
      });
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    createMutation.mutate({
      name: formData.name,
      parameters: {
        industries: formData.industries,
        min_employees: formData.min_employees ? parseInt(formData.min_employees) : undefined,
        max_employees: formData.max_employees ? parseInt(formData.max_employees) : undefined,
        min_revenue: formData.min_revenue ? parseInt(formData.min_revenue) : undefined,
        max_revenue: formData.max_revenue ? parseInt(formData.max_revenue) : undefined,
        headquarters_states: formData.headquarters_states,
        keywords: formData.keywords.split(',').map(k => k.trim()).filter(Boolean),
        must_have_website: true,
      },
      max_results: parseInt(formData.max_results),
      auto_enrich_leadership: formData.auto_enrich_leadership,
    });
  };

  const toggleIndustry = (industry: string) => {
    setFormData(prev => ({
      ...prev,
      industries: prev.industries.includes(industry)
        ? prev.industries.filter(i => i !== industry)
        : [...prev.industries, industry],
    }));
  };

  const toggleState = (state: string) => {
    setFormData(prev => ({
      ...prev,
      headquarters_states: prev.headquarters_states.includes(state)
        ? prev.headquarters_states.filter(s => s !== state)
        : [...prev.headquarters_states, state],
    }));
  };

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Company Discovery</h1>
          <p className="text-slate-600">Find companies matching your criteria</p>
        </div>
        <button
          onClick={() => setShowForm(!showForm)}
          className="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 transition"
        >
          {showForm ? 'Cancel' : 'New Search'}
        </button>
      </div>

      {/* New Search Form */}
      {showForm && (
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <h2 className="text-lg font-semibold mb-4">Create Discovery Search</h2>
          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Search Name */}
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">
                Search Name *
              </label>
              <input
                type="text"
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                placeholder="e.g., Healthcare SMBs in California"
                className="w-full border rounded-lg px-3 py-2"
                required
              />
            </div>

            {/* Industries */}
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-2">
                Target Industries
              </label>
              <div className="flex flex-wrap gap-2">
                {industries.map((industry) => (
                  <button
                    key={industry}
                    type="button"
                    onClick={() => toggleIndustry(industry)}
                    className={clsx(
                      'px-3 py-1 rounded-full text-sm transition',
                      formData.industries.includes(industry)
                        ? 'bg-primary-600 text-white'
                        : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                    )}
                  >
                    {industry}
                  </button>
                ))}
              </div>
            </div>

            {/* Size Filters */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  Min Employees
                </label>
                <input
                  type="number"
                  value={formData.min_employees}
                  onChange={(e) => setFormData({ ...formData, min_employees: e.target.value })}
                  placeholder="e.g., 50"
                  className="w-full border rounded-lg px-3 py-2"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  Max Employees
                </label>
                <input
                  type="number"
                  value={formData.max_employees}
                  onChange={(e) => setFormData({ ...formData, max_employees: e.target.value })}
                  placeholder="e.g., 500"
                  className="w-full border rounded-lg px-3 py-2"
                />
              </div>
            </div>

            {/* Revenue Filters */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  Min Revenue (USD)
                </label>
                <input
                  type="number"
                  value={formData.min_revenue}
                  onChange={(e) => setFormData({ ...formData, min_revenue: e.target.value })}
                  placeholder="e.g., 1000000"
                  className="w-full border rounded-lg px-3 py-2"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  Max Revenue (USD)
                </label>
                <input
                  type="number"
                  value={formData.max_revenue}
                  onChange={(e) => setFormData({ ...formData, max_revenue: e.target.value })}
                  placeholder="e.g., 50000000"
                  className="w-full border rounded-lg px-3 py-2"
                />
              </div>
            </div>

            {/* States */}
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-2">
                Headquarters States
              </label>
              <div className="flex flex-wrap gap-2">
                {usStates.map((state) => (
                  <button
                    key={state}
                    type="button"
                    onClick={() => toggleState(state)}
                    className={clsx(
                      'px-2 py-1 rounded text-xs transition',
                      formData.headquarters_states.includes(state)
                        ? 'bg-primary-600 text-white'
                        : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                    )}
                  >
                    {state}
                  </button>
                ))}
              </div>
            </div>

            {/* Keywords */}
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">
                Keywords (comma-separated)
              </label>
              <input
                type="text"
                value={formData.keywords}
                onChange={(e) => setFormData({ ...formData, keywords: e.target.value })}
                placeholder="e.g., SaaS, B2B, enterprise"
                className="w-full border rounded-lg px-3 py-2"
              />
            </div>

            {/* Options */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  Max Results
                </label>
                <select
                  value={formData.max_results}
                  onChange={(e) => setFormData({ ...formData, max_results: e.target.value })}
                  className="w-full border rounded-lg px-3 py-2"
                >
                  <option value="25">25</option>
                  <option value="50">50</option>
                  <option value="75">75</option>
                  <option value="100">100</option>
                </select>
              </div>
              <div className="flex items-end">
                <label className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    checked={formData.auto_enrich_leadership}
                    onChange={(e) => setFormData({ ...formData, auto_enrich_leadership: e.target.checked })}
                    className="rounded"
                  />
                  <span className="text-sm text-slate-700">Auto-search for CTO/CIO</span>
                </label>
              </div>
            </div>

            <div className="flex justify-end gap-3">
              <button
                type="button"
                onClick={() => setShowForm(false)}
                className="px-4 py-2 border rounded-lg hover:bg-slate-50"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={createMutation.isPending || !formData.name}
                className="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50"
              >
                {createMutation.isPending ? 'Creating...' : 'Run Search'}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Search List */}
      {isLoading ? (
        <div className="text-center py-8">Loading searches...</div>
      ) : searches && searches.length > 0 ? (
        <div className="bg-white rounded-lg shadow overflow-hidden">
          <table className="min-w-full divide-y divide-slate-200">
            <thead className="bg-slate-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase">
                  Search Name
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase">
                  Status
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase">
                  Found
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase">
                  Good
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase">
                  Potential
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase">
                  CTO/CIO
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase">
                  Converted
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-slate-500 uppercase">
                  Actions
                </th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-slate-200">
              {searches.map((search: DiscoverySearch) => (
                <tr key={search.id} className="hover:bg-slate-50">
                  <td className="px-6 py-4 whitespace-nowrap">
                    <Link
                      href={`/discovery/${search.id}`}
                      className="text-primary-600 hover:text-primary-800 font-medium"
                    >
                      {search.name}
                    </Link>
                    {search.description && (
                      <p className="text-sm text-slate-500">{search.description}</p>
                    )}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <StatusBadge status={search.status} />
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm">
                    {search.total_found || 0}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <span className="text-green-600 font-medium">{search.good_count || 0}</span>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <span className="text-yellow-600 font-medium">{search.potential_count || 0}</span>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm">
                    {search.cto_cio_count || 0}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm">
                    {search.converted_count || 0}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-sm">
                    <Link
                      href={`/discovery/${search.id}`}
                      className="text-primary-600 hover:text-primary-800"
                    >
                      View Results
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="bg-white rounded-lg shadow p-8 text-center">
          <div className="text-4xl mb-4">🔍</div>
          <h3 className="text-lg font-medium text-slate-900 mb-2">No searches yet</h3>
          <p className="text-slate-600 mb-4">
            Create your first discovery search to find companies matching your criteria.
          </p>
          <button
            onClick={() => setShowForm(true)}
            className="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700"
          >
            Create Search
          </button>
        </div>
      )}
    </div>
  );
}
