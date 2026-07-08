import Link from "next/link";

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-white">
      {/* Nav */}
      <nav className="border-b border-gray-100 px-6 py-4 flex items-center justify-between max-w-6xl mx-auto">
        <span className="text-xl font-bold text-blue-600">CertGuard</span>
        <div className="flex gap-4 items-center">
          <Link href="#pricing" className="text-sm text-gray-600 hover:text-gray-900">Pricing</Link>
          <Link href="/api/auth/login" className="text-sm text-gray-600 hover:text-gray-900">Login</Link>
          <Link
            href="/api/auth/login?screen_hint=signup"
            className="bg-blue-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-blue-700"
          >
            Start free trial
          </Link>
        </div>
      </nav>

      {/* Hero */}
      <section className="max-w-4xl mx-auto px-6 py-24 text-center">
        <span className="bg-blue-50 text-blue-700 text-xs font-semibold px-3 py-1 rounded-full">
          Built for IT & Security teams
        </span>
        <h1 className="mt-6 text-5xl font-bold tracking-tight text-gray-900 leading-tight">
          Never let a certificate<br />expire again.
        </h1>
        <p className="mt-6 text-xl text-gray-500 max-w-2xl mx-auto">
          CertGuard discovers your SSL/TLS certificates, monitors expiration dates,
          and alerts your team before outages happen. No agents. No complexity.
        </p>
        <div className="mt-10 flex gap-4 justify-center">
          <Link
            href="/api/auth/login?screen_hint=signup"
            className="bg-blue-600 text-white px-6 py-3 rounded-lg font-medium hover:bg-blue-700 text-lg"
          >
            Start 14-day free trial
          </Link>
          <Link
            href="#pricing"
            className="border border-gray-200 px-6 py-3 rounded-lg font-medium text-gray-700 hover:bg-gray-50 text-lg"
          >
            View pricing
          </Link>
        </div>
        <p className="mt-4 text-sm text-gray-400">No credit card required · Cancel anytime</p>
      </section>

      {/* Features */}
      <section className="bg-gray-50 py-20">
        <div className="max-w-5xl mx-auto px-6">
          <h2 className="text-3xl font-bold text-center text-gray-900 mb-12">
            Everything you need to stay ahead of certificate expiry
          </h2>
          <div className="grid md:grid-cols-3 gap-8">
            {[
              { icon: "🔍", title: "Auto-Discovery", desc: "Scan any domain or IP on any port. We retrieve and parse the certificate instantly." },
              { icon: "⏰", title: "Expiry Alerts", desc: "Configurable alerts at 90, 60, 30, 14, 7, and 1 days before expiry. Via email, Slack, or Teams." },
              { icon: "📊", title: "Dashboard & Reports", desc: "See your entire certificate inventory at a glance. Export to CSV for audits and compliance." },
              { icon: "🔄", title: "Daily Auto-Scan", desc: "Every certificate is re-scanned daily at 2 AM UTC. Days-until-expiry always stays current." },
              { icon: "💳", title: "Simple Billing", desc: "Flat monthly fee. No per-alert charges. No overages. Cancel or upgrade anytime." },
              { icon: "🔐", title: "Secure by Design", desc: "Auth0 authentication. Row-level org isolation. Audit log on every action." },
            ].map((f) => (
              <div key={f.title} className="bg-white rounded-xl p-6 border border-gray-100">
                <div className="text-3xl mb-3">{f.icon}</div>
                <h3 className="font-semibold text-gray-900 mb-2">{f.title}</h3>
                <p className="text-sm text-gray-500">{f.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Pricing */}
      <section id="pricing" className="py-20 max-w-5xl mx-auto px-6">
        <h2 className="text-3xl font-bold text-center text-gray-900 mb-4">Simple, transparent pricing</h2>
        <p className="text-center text-gray-500 mb-12">14-day free trial on all plans. No credit card required.</p>
        <div className="grid md:grid-cols-4 gap-6">
          {[
            { name: "Starter", price: 49, certs: 25, users: 2, highlight: false },
            { name: "Professional", price: 99, certs: 100, users: 5, highlight: true },
            { name: "Business", price: 199, certs: 500, users: 15, highlight: false },
            { name: "Enterprise", price: 499, certs: "Unlimited", users: "Unlimited", highlight: false },
          ].map((plan) => (
            <div
              key={plan.name}
              className={`rounded-xl p-6 border ${plan.highlight ? "border-blue-500 ring-2 ring-blue-500 bg-blue-50" : "border-gray-200 bg-white"}`}
            >
              {plan.highlight && (
                <span className="bg-blue-600 text-white text-xs font-bold px-2 py-0.5 rounded mb-2 inline-block">
                  MOST POPULAR
                </span>
              )}
              <h3 className="font-bold text-gray-900 text-lg">{plan.name}</h3>
              <div className="mt-2 mb-4">
                <span className="text-3xl font-bold">${plan.price}</span>
                <span className="text-gray-500">/mo</span>
              </div>
              <ul className="text-sm text-gray-600 space-y-2 mb-6">
                <li>✓ {plan.certs} certificates</li>
                <li>✓ {plan.users} team members</li>
                <li>✓ Email alerts</li>
                <li>✓ CSV export</li>
                {plan.name !== "Starter" && <li>✓ API access</li>}
                {(plan.name === "Business" || plan.name === "Enterprise") && <li>✓ Slack / Teams</li>}
                {plan.name === "Enterprise" && <li>✓ SSO / SAML</li>}
              </ul>
              <Link
                href="/api/auth/login?screen_hint=signup"
                className={`block text-center py-2 rounded-lg text-sm font-medium ${plan.highlight ? "bg-blue-600 text-white hover:bg-blue-700" : "border border-gray-200 text-gray-700 hover:bg-gray-50"}`}
              >
                Start free trial
              </Link>
            </div>
          ))}
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-gray-100 py-8 text-center text-sm text-gray-400">
        © {new Date().getFullYear()} CertGuard. All rights reserved.
      </footer>
    </div>
  );
}
