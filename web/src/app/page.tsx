import Link from 'next/link';

export default function Home() {
  return (
    <div className="max-w-4xl mx-auto">
      <div className="text-center py-12">
        <h1 className="text-4xl font-bold text-slate-900 mb-4">
          Welcome to LeadForge
        </h1>
        <p className="text-xl text-slate-600 mb-8">
          AI-powered lead management and personalized landing page generation
        </p>

        <div className="grid md:grid-cols-3 gap-6 mt-12">
          <Link
            href="/leads"
            className="block p-6 bg-white rounded-lg shadow hover:shadow-md transition"
          >
            <div className="text-3xl mb-3">📋</div>
            <h2 className="text-xl font-semibold mb-2">Lead List</h2>
            <p className="text-slate-600">
              View, filter, and manage your leads
            </p>
          </Link>

          <Link
            href="/pipeline"
            className="block p-6 bg-white rounded-lg shadow hover:shadow-md transition"
          >
            <div className="text-3xl mb-3">📊</div>
            <h2 className="text-xl font-semibold mb-2">Pipeline</h2>
            <p className="text-slate-600">
              Kanban view of your sales pipeline
            </p>
          </Link>

          <Link
            href="/dashboard"
            className="block p-6 bg-white rounded-lg shadow hover:shadow-md transition"
          >
            <div className="text-3xl mb-3">📈</div>
            <h2 className="text-xl font-semibold mb-2">Dashboard</h2>
            <p className="text-slate-600">
              Analytics and overview metrics
            </p>
          </Link>
        </div>
      </div>

      <div className="mt-16 bg-white rounded-lg shadow p-8">
        <h2 className="text-2xl font-bold mb-4">Quick Start</h2>
        <ol className="list-decimal list-inside space-y-3 text-slate-700">
          <li>
            <strong>Import leads</strong> via CSV upload or add them manually
          </li>
          <li>
            <strong>Add enrichment data</strong> from your allowed sources
          </li>
          <li>
            <strong>Review scores</strong> - leads are automatically scored based on signals
          </li>
          <li>
            <strong>Generate pages</strong> - AI creates personalized landing pages
          </li>
          <li>
            <strong>Track outreach</strong> - log touches and move leads through pipeline
          </li>
        </ol>
      </div>
    </div>
  );
}
