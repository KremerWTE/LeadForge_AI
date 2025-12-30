'use client';

import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useParams, useRouter } from 'next/navigation';
import Link from 'next/link';
import { discoveryApi, DiscoveredCompany } from '@/lib/api';
import clsx from 'clsx';

function RatingBadge({ rating }: { rating: string }) {
  const colors: Record<string, string> = {
    unrated: 'bg-gray-100 text-gray-600',
    good: 'bg-green-100 text-green-800',
    potential: 'bg-yellow-100 text-yellow-800',
    bad: 'bg-red-100 text-red-800',
    archived: 'bg-slate-100 text-slate-500',
  };

  return (
    <span className={clsx('px-2 py-1 rounded-full text-xs font-medium', colors[rating])}>
      {rating}
    </span>
  );
}

function LeadershipBadge({ contacts }: { contacts: any[] }) {
  const hasCTO = contacts.some(c => c.is_cto);
  const hasCIO = contacts.some(c => c.is_cio);

  if (!hasCTO && !hasCIO) return null;

  return (
    <div className="flex gap-1">
      {hasCTO && (
        <span className="px-2 py-0.5 bg-purple-100 text-purple-800 rounded text-xs">CTO</span>
      )}
      {hasCIO && (
        <span className="px-2 py-0.5 bg-indigo-100 text-indigo-800 rounded text-xs">CIO</span>
      )}
    </div>
  );
}

export default function SearchResultsPage() {
  const params = useParams();
  const router = useRouter();
  const queryClient = useQueryClient();
  const searchId = params.searchId as string;

  const [filters, setFilters] = useState({
    rating: '',
    has_cto_cio: '',
  });

  const [selectedCompanies, setSelectedCompanies] = useState<string[]>([]);

  const { data: search, isLoading: searchLoading } = useQuery({
    queryKey: ['discovery-search', searchId],
    queryFn: () => discoveryApi.getSearch(searchId),
  });

  const { data: companies, isLoading: companiesLoading } = useQuery({
    queryKey: ['discovered-companies', searchId, filters],
    queryFn: () => discoveryApi.listCompanies(searchId, {
      rating: filters.rating || undefined,
      has_cto_cio: filters.has_cto_cio === 'true' ? true : filters.has_cto_cio === 'false' ? false : undefined,
    }),
    enabled: !!searchId,
  });

  const rateMutation = useMutation({
    mutationFn: ({ companyId, rating }: { companyId: string; rating: string }) =>
      discoveryApi.rateCompany(companyId, rating),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['discovered-companies'] });
      queryClient.invalidateQueries({ queryKey: ['discovery-search'] });
    },
  });

  const convertMutation = useMutation({
    mutationFn: (companyId: string) => discoveryApi.convertToLead(companyId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['discovered-companies'] });
      queryClient.invalidateQueries({ queryKey: ['discovery-search'] });
    },
  });

  const bulkConvertMutation = useMutation({
    mutationFn: (companyIds: string[]) => discoveryApi.bulkConvert(companyIds),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['discovered-companies'] });
      queryClient.invalidateQueries({ queryKey: ['discovery-search'] });
      setSelectedCompanies([]);
    },
  });

  const enrichMutation = useMutation({
    mutationFn: (companyId: string) => discoveryApi.enrichCompany(companyId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['discovered-companies'] });
    },
  });

  const toggleSelect = (id: string) => {
    setSelectedCompanies(prev =>
      prev.includes(id) ? prev.filter(c => c !== id) : [...prev, id]
    );
  };

  const selectAll = () => {
    if (companies) {
      const unconverted = companies.filter((c: DiscoveredCompany) => !c.converted_to_lead_id);
      setSelectedCompanies(unconverted.map((c: DiscoveredCompany) => c.id));
    }
  };

  if (searchLoading) {
    return <div className="text-center py-8">Loading search...</div>;
  }

  if (!search) {
    return <div className="text-center py-8 text-red-600">Search not found</div>;
  }

  return (
    <div>
      {/* Header */}
      <div className="flex justify-between items-start mb-6">
        <div>
          <Link href="/discovery" className="text-sm text-slate-500 hover:text-slate-700 mb-2 block">
            ← Back to Searches
          </Link>
          <h1 className="text-2xl font-bold text-slate-900">{search.name}</h1>
          <div className="flex gap-4 mt-2 text-sm text-slate-600">
            <span>Found: <strong>{search.total_found}</strong></span>
            <span className="text-green-600">Good: <strong>{search.good_count}</strong></span>
            <span className="text-yellow-600">Potential: <strong>{search.potential_count}</strong></span>
            <span>CTO/CIO: <strong>{search.cto_cio_count}</strong></span>
            <span>Converted: <strong>{search.converted_count}</strong></span>
          </div>
        </div>
        {selectedCompanies.length > 0 && (
          <button
            onClick={() => bulkConvertMutation.mutate(selectedCompanies)}
            disabled={bulkConvertMutation.isPending}
            className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700"
          >
            Convert {selectedCompanies.length} to Leads
          </button>
        )}
      </div>

      {/* Filters */}
      <div className="bg-white rounded-lg shadow p-4 mb-6">
        <div className="flex gap-4 items-center">
          <select
            value={filters.rating}
            onChange={(e) => setFilters({ ...filters, rating: e.target.value })}
            className="border rounded-lg px-3 py-2"
          >
            <option value="">All Ratings</option>
            <option value="unrated">Unrated</option>
            <option value="good">Good</option>
            <option value="potential">Potential</option>
            <option value="bad">Bad</option>
          </select>

          <select
            value={filters.has_cto_cio}
            onChange={(e) => setFilters({ ...filters, has_cto_cio: e.target.value })}
            className="border rounded-lg px-3 py-2"
          >
            <option value="">All Companies</option>
            <option value="true">Has CTO/CIO</option>
            <option value="false">No CTO/CIO</option>
          </select>

          <button
            onClick={selectAll}
            className="text-sm text-primary-600 hover:underline"
          >
            Select All Unconverted
          </button>
        </div>
      </div>

      {/* Companies Table */}
      {companiesLoading ? (
        <div className="text-center py-8">Loading companies...</div>
      ) : companies && companies.length > 0 ? (
        <div className="bg-white rounded-lg shadow overflow-hidden">
          <table className="min-w-full divide-y divide-slate-200">
            <thead className="bg-slate-50">
              <tr>
                <th className="px-4 py-3 w-10">
                  <input
                    type="checkbox"
                    checked={selectedCompanies.length > 0}
                    onChange={() => selectedCompanies.length > 0 ? setSelectedCompanies([]) : selectAll()}
                    className="rounded"
                  />
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-slate-500 uppercase">
                  Company
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-slate-500 uppercase">
                  Industry
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-slate-500 uppercase">
                  Size
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-slate-500 uppercase">
                  Location
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-slate-500 uppercase">
                  Leadership
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-slate-500 uppercase">
                  Rating
                </th>
                <th className="px-4 py-3 text-left text-xs font-medium text-slate-500 uppercase">
                  Actions
                </th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-slate-200">
              {companies.map((company: DiscoveredCompany) => (
                <tr key={company.id} className="hover:bg-slate-50">
                  <td className="px-4 py-4">
                    {!company.converted_to_lead_id && (
                      <input
                        type="checkbox"
                        checked={selectedCompanies.includes(company.id)}
                        onChange={() => toggleSelect(company.id)}
                        className="rounded"
                      />
                    )}
                  </td>
                  <td className="px-4 py-4">
                    <div className="font-medium text-slate-900">{company.company_name}</div>
                    {company.domain && (
                      <a
                        href={`https://${company.domain}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-sm text-primary-600 hover:underline"
                      >
                        {company.domain}
                      </a>
                    )}
                  </td>
                  <td className="px-4 py-4 text-sm text-slate-600">
                    {company.industry || '-'}
                  </td>
                  <td className="px-4 py-4 text-sm text-slate-600">
                    {company.employee_range || (company.employee_count ? `~${company.employee_count}` : '-')}
                  </td>
                  <td className="px-4 py-4 text-sm text-slate-600">
                    {company.headquarters_city && company.headquarters_state
                      ? `${company.headquarters_city}, ${company.headquarters_state}`
                      : company.headquarters_state || '-'}
                  </td>
                  <td className="px-4 py-4">
                    {company.leadership_contacts && company.leadership_contacts.length > 0 ? (
                      <div>
                        <LeadershipBadge contacts={company.leadership_contacts} />
                        <div className="text-xs text-slate-500 mt-1">
                          {company.leadership_contacts.map((c: any) => c.full_name).join(', ')}
                        </div>
                      </div>
                    ) : (
                      <button
                        onClick={() => enrichMutation.mutate(company.id)}
                        disabled={enrichMutation.isPending}
                        className="text-xs text-primary-600 hover:underline"
                      >
                        Search Leadership
                      </button>
                    )}
                  </td>
                  <td className="px-4 py-4">
                    <select
                      value={company.rating}
                      onChange={(e) => rateMutation.mutate({ companyId: company.id, rating: e.target.value })}
                      className={clsx(
                        'text-xs border rounded px-2 py-1',
                        company.rating === 'good' && 'bg-green-50 border-green-200',
                        company.rating === 'potential' && 'bg-yellow-50 border-yellow-200',
                        company.rating === 'bad' && 'bg-red-50 border-red-200',
                      )}
                    >
                      <option value="unrated">Unrated</option>
                      <option value="good">Good</option>
                      <option value="potential">Potential</option>
                      <option value="bad">Bad</option>
                      <option value="archived">Archived</option>
                    </select>
                  </td>
                  <td className="px-4 py-4 text-sm">
                    {company.converted_to_lead_id ? (
                      <Link
                        href={`/leads/${company.converted_to_lead_id}`}
                        className="text-green-600 hover:underline"
                      >
                        View Lead
                      </Link>
                    ) : (
                      <button
                        onClick={() => convertMutation.mutate(company.id)}
                        disabled={convertMutation.isPending}
                        className="text-primary-600 hover:underline"
                      >
                        Convert to Lead
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="bg-white rounded-lg shadow p-8 text-center">
          <p className="text-slate-600">No companies found matching your filters.</p>
        </div>
      )}
    </div>
  );
}
