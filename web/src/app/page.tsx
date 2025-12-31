import Link from 'next/link';

export default function Home() {
  return (
    <div className="max-w-5xl mx-auto">
      <div className="text-center py-12">
        <h1 className="text-4xl font-bold text-slate-900 mb-4">
          Welcome to LeadForge
        </h1>
        <p className="text-xl text-slate-600 mb-8">
          AI-powered lead discovery, management, and personalized landing page generation
        </p>

        <div className="grid md:grid-cols-3 gap-6 mt-12">
          <Link
            href="/discovery"
            className="block p-6 bg-gradient-to-br from-blue-50 to-indigo-50 border border-blue-100 rounded-lg shadow hover:shadow-md transition"
          >
            <div className="text-3xl mb-3">🔍</div>
            <h2 className="text-xl font-semibold mb-2">Discovery</h2>
            <p className="text-slate-600">
              Find new companies using AI search
            </p>
          </Link>

          <Link
            href="/leads"
            className="block p-6 bg-white rounded-lg shadow hover:shadow-md transition"
          >
            <div className="text-3xl mb-3">📋</div>
            <h2 className="text-xl font-semibold mb-2">Leads</h2>
            <p className="text-slate-600">
              View, filter, and manage your leads
            </p>
          </Link>

          <Link
            href="/tasks"
            className="block p-6 bg-white rounded-lg shadow hover:shadow-md transition"
          >
            <div className="text-3xl mb-3">✅</div>
            <h2 className="text-xl font-semibold mb-2">Tasks</h2>
            <p className="text-slate-600">
              Follow-ups and reminders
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

      <div className="mt-12 grid md:grid-cols-2 gap-8">
        <div className="bg-white rounded-lg shadow p-8">
          <h2 className="text-2xl font-bold mb-4">Quick Start</h2>
          <ol className="list-decimal list-inside space-y-3 text-slate-700">
            <li>
              <strong>Discover companies</strong> - Use AI to find companies in your target industries
            </li>
            <li>
              <strong>Rate prospects</strong> - Mark them as good, potential, or bad
            </li>
            <li>
              <strong>Convert to leads</strong> - Move good prospects into your pipeline
            </li>
            <li>
              <strong>Generate pages</strong> - AI creates personalized landing pages
            </li>
            <li>
              <strong>Track outreach</strong> - Log communications and follow-ups
            </li>
          </ol>
        </div>

        <div className="bg-gradient-to-br from-primary-50 to-blue-50 rounded-lg shadow p-8">
          <h2 className="text-2xl font-bold mb-4">Industry Focus</h2>
          <p className="text-slate-700 mb-4">LeadForge is optimized for finding:</p>
          <ul className="space-y-2 text-slate-700">
            <li className="flex items-center gap-2">
              <span className="text-primary-600">✓</span>
              <strong>Technology companies</strong> - SaaS, consulting, IT services
            </li>
            <li className="flex items-center gap-2">
              <span className="text-primary-600">✓</span>
              <strong>Churches & religious orgs</strong> - Websites, donation systems
            </li>
            <li className="flex items-center gap-2">
              <span className="text-primary-600">✓</span>
              <strong>Sprinter van services</strong> - Mobile businesses, fleet companies
            </li>
            <li className="flex items-center gap-2">
              <span className="text-primary-600">✓</span>
              <strong>Healthcare, retail, construction</strong> - and many more
            </li>
          </ul>
        </div>
      </div>
    </div>
  );
}
