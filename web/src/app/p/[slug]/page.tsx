import { Metadata } from 'next';

// This would be a server component that fetches the page data
// For now, we'll create a placeholder that shows the structure

interface PageProps {
  params: { slug: string };
}

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  // In production, fetch the page data and generate proper metadata
  return {
    title: 'LeadForge - Personalized Consultation',
    description: 'See how we can help improve your digital presence',
  };
}

export default async function PublicPage({ params }: PageProps) {
  const { slug } = params;

  // In production, this would fetch the page from the API
  // For now, show a placeholder structure

  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-50 to-white">
      <div className="max-w-3xl mx-auto px-4 py-12">
        {/* Header */}
        <div className="text-center mb-12">
          <h1 className="text-4xl font-bold text-slate-900 mb-4">
            Let&apos;s Improve Your Digital Presence
          </h1>
          <p className="text-xl text-slate-600">
            Based on public-facing signals, we&apos;ve identified opportunities
            to help your business grow online.
          </p>
        </div>

        {/* Quick Wins */}
        <div className="bg-white rounded-xl shadow-lg p-8 mb-8">
          <h2 className="text-2xl font-bold mb-6">Quick Wins We Can Deliver</h2>
          <div className="space-y-4">
            <div className="flex gap-4 p-4 bg-green-50 rounded-lg">
              <div className="w-8 h-8 bg-green-500 rounded-full flex items-center justify-center text-white font-bold">1</div>
              <div>
                <h3 className="font-semibold">Improve Site Speed</h3>
                <p className="text-slate-600">Optimizing load times can significantly improve user engagement and search rankings.</p>
              </div>
            </div>
            <div className="flex gap-4 p-4 bg-green-50 rounded-lg">
              <div className="w-8 h-8 bg-green-500 rounded-full flex items-center justify-center text-white font-bold">2</div>
              <div>
                <h3 className="font-semibold">Mobile Optimization</h3>
                <p className="text-slate-600">Ensuring your site works well on mobile devices is crucial for reaching today&apos;s users.</p>
              </div>
            </div>
            <div className="flex gap-4 p-4 bg-green-50 rounded-lg">
              <div className="w-8 h-8 bg-green-500 rounded-full flex items-center justify-center text-white font-bold">3</div>
              <div>
                <h3 className="font-semibold">Clear Call-to-Action</h3>
                <p className="text-slate-600">A prominent contact form or booking button makes it easy for visitors to reach you.</p>
              </div>
            </div>
          </div>
        </div>

        {/* CTA */}
        <div className="text-center mb-12">
          <a
            href="#book"
            className="inline-block px-8 py-4 bg-primary-600 text-white text-xl font-semibold rounded-lg hover:bg-primary-700 transition shadow-lg"
          >
            Book a Free Consultation
          </a>
          <p className="text-slate-500 mt-3">No obligation. 30-minute call.</p>
        </div>

        {/* FAQ */}
        <div className="bg-white rounded-xl shadow-lg p-8">
          <h2 className="text-2xl font-bold mb-6">Frequently Asked Questions</h2>
          <div className="space-y-4">
            <details className="group">
              <summary className="cursor-pointer font-semibold text-slate-900 flex justify-between items-center">
                How long does a typical project take?
                <span className="text-primary-600 group-open:rotate-180 transition">+</span>
              </summary>
              <p className="text-slate-600 mt-2 pl-4">
                Most projects are completed within 4-8 weeks, depending on scope and complexity.
              </p>
            </details>
            <details className="group">
              <summary className="cursor-pointer font-semibold text-slate-900 flex justify-between items-center">
                What&apos;s the investment?
                <span className="text-primary-600 group-open:rotate-180 transition">+</span>
              </summary>
              <p className="text-slate-600 mt-2 pl-4">
                We offer flexible engagement models to fit different budgets. Let&apos;s discuss your needs.
              </p>
            </details>
          </div>
        </div>

        {/* Footer */}
        <div className="text-center mt-12 text-slate-500 text-sm">
          Powered by LeadForge
        </div>
      </div>
    </div>
  );
}
