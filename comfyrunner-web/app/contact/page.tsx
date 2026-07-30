export const metadata = {
  title: 'Contact Us - ComfyRunner',
  description: 'Get in touch with the ComfyRunner team. We\'re here to help with questions, support, and feedback.',
}

export default function ContactPage() {
  return (
    <div className="min-h-screen py-20">
      <div className="container mx-auto px-4 sm:px-6 lg:px-8">
        <div className="max-w-4xl mx-auto">
          <h1 className="text-4xl md:text-5xl font-bold mb-4">Contact Us</h1>
          <p className="text-gray-400 text-sm mb-12">We'd love to hear from you. Get in touch with any questions or feedback.</p>

          <div className="space-y-8">
            <section className="space-y-4">
              <h2 className="text-2xl font-semibold text-white">Get in Touch</h2>
              <p className="text-gray-300 leading-relaxed">
                Have a question about ComfyRunner? Need help with your account? Want to share feedback or suggest a feature? 
                We're here to help. Reach out to us through any of the channels below, and we'll get back to you as soon as possible.
              </p>
            </section>

            <div className="grid md:grid-cols-2 gap-6">
              {/* Email Card */}
              <div className="bg-gray-900/30 border border-gray-800 rounded-2xl p-6">
                <div className="flex items-center gap-3 mb-4">
                  <div className="w-12 h-12 bg-blue-600/20 rounded-lg flex items-center justify-center">
                    <svg className="h-6 w-6 text-blue-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                    </svg>
                  </div>
                  <h3 className="text-lg font-semibold text-white">Email</h3>
                </div>
                <p className="text-gray-400 text-sm mb-3">Send us an email and we'll respond within 24-48 hours.</p>
                <a 
                  href="mailto:support@comfyrunner.com" 
                  className="text-blue-400 hover:text-blue-300 transition-colors break-all"
                >
                  support@comfyrunner.com
                </a>
              </div>

              {/* Social Media Card */}
              <div className="bg-gray-900/30 border border-gray-800 rounded-2xl p-6">
                <div className="flex items-center gap-3 mb-4">
                  <div className="w-12 h-12 bg-purple-600/20 rounded-lg flex items-center justify-center">
                    <svg className="h-6 w-6 text-purple-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
                    </svg>
                  </div>
                  <h3 className="text-lg font-semibold text-white">Social Media</h3>
                </div>
                <p className="text-gray-400 text-sm mb-4">Follow us and stay updated on the latest news and features.</p>
                <div className="flex flex-wrap gap-3">
                  <a
                    href="https://www.youtube.com/@BrouslaWorkflows"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center gap-2 px-3 py-2 bg-gray-800/50 hover:bg-gray-800 rounded-lg transition-colors group"
                  >
                    <svg className="h-5 w-5 text-gray-400 group-hover:text-red-500 transition-colors" fill="currentColor" viewBox="0 0 24 24">
                      <path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/>
                    </svg>
                    <span className="text-sm text-gray-300 group-hover:text-white transition-colors">YouTube</span>
                  </a>
                </div>
              </div>
            </div>

            <section className="space-y-4 pt-8 border-t border-gray-800">
              <h2 className="text-2xl font-semibold text-white">Response Times</h2>
              <p className="text-gray-300 leading-relaxed">
                We aim to respond to all inquiries within 24-48 hours during business days. For urgent matters or technical 
                support issues, please include "URGENT" in your subject line, and we'll prioritize your request.
              </p>
            </section>

            <section className="space-y-4">
              <h2 className="text-2xl font-semibold text-white">What We Can Help With</h2>
              <ul className="list-disc list-inside text-gray-300 space-y-2 ml-4">
                <li>Account and subscription questions</li>
                <li>Technical support and troubleshooting</li>
                <li>Feature requests and feedback</li>
                <li>Partnership and collaboration inquiries</li>
                <li>General questions about ComfyRunner</li>
              </ul>
            </section>

            <section className="space-y-4 pt-8 border-t border-gray-800">
              <p className="text-gray-400 text-sm">
                For more information about our company and mission, visit our <a href="/about" className="text-blue-400 hover:text-blue-300 underline">about page</a>.
              </p>
            </section>
          </div>
        </div>
      </div>
    </div>
  )
}
