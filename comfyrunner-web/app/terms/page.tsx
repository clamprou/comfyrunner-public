export const metadata = {
  title: 'Terms of Service - ComfyRunner',
  description: 'Terms of Service for ComfyRunner AI workflow automation platform.',
}

export default function TermsPage() {
  return (
    <div className="min-h-screen py-20">
      <div className="container mx-auto px-4 sm:px-6 lg:px-8">
        <div className="max-w-4xl mx-auto">
          <h1 className="text-4xl md:text-5xl font-bold mb-4">Terms of Service</h1>
          <p className="text-gray-400 text-sm mb-12">Last updated: {new Date().toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' })}</p>

          <div className="prose prose-invert max-w-none space-y-8">
            <section className="space-y-4">
              <h2 className="text-2xl font-semibold text-white">1. Description of Service</h2>
              <p className="text-gray-300 leading-relaxed">
                ComfyRunner is a desktop application that enables you to create, manage, and execute AI workflows using ComfyUI. 
                The service provides tools for generating and organizing workflow prompts, scheduling workflow execution, 
                and managing your AI workflow projects. Some features may require a subscription plan.
              </p>
            </section>

            <section className="space-y-4">
              <h2 className="text-2xl font-semibold text-white">2. Account Responsibilities</h2>
              <p className="text-gray-300 leading-relaxed">
                When you create an account with ComfyRunner, you are responsible for:
              </p>
              <ul className="list-disc list-inside text-gray-300 space-y-2 ml-4">
                <li>Maintaining the security and confidentiality of your account credentials</li>
                <li>All activities that occur under your account</li>
                <li>Providing accurate and complete information when creating your account</li>
                <li>Keeping your email address up to date for important service communications</li>
                <li>Notifying us immediately if you suspect unauthorized access to your account</li>
              </ul>
              <p className="text-gray-300 leading-relaxed">
                You may not share your account credentials with others or use another person's account. 
                Each account is intended for use by a single individual or organization.
              </p>
            </section>

            <section className="space-y-4">
              <h2 className="text-2xl font-semibold text-white">3. Subscription and Billing</h2>
              <p className="text-gray-300 leading-relaxed">
                ComfyRunner offers subscription plans that provide access to additional features and workflow execution limits. 
                All billing is handled through our third-party payment provider, Stripe. By subscribing to a paid plan, you agree to:
              </p>
              <ul className="list-disc list-inside text-gray-300 space-y-2 ml-4">
                <li>Pay the subscription fee associated with your chosen plan</li>
                <li>Automatic renewal of your subscription at the end of each billing period unless cancelled</li>
                <li>Price changes being applied to your next billing cycle after advance notice</li>
                <li>Payment processing through Stripe, which is subject to Stripe's terms and privacy policy</li>
              </ul>
              <p className="text-gray-300 leading-relaxed">
                Subscription fees are billed in advance on a monthly basis. You may cancel your subscription at any time 
                through your account settings, and your access to paid features will continue until the end of your current billing period. 
                Refunds are not provided for partial billing periods.
              </p>
            </section>

            <section className="space-y-4">
              <h2 className="text-2xl font-semibold text-white">4. Acceptable Use</h2>
              <p className="text-gray-300 leading-relaxed">
                You agree to use ComfyRunner only for lawful purposes and in accordance with these Terms. You agree not to:
              </p>
              <ul className="list-disc list-inside text-gray-300 space-y-2 ml-4">
                <li>Use the service to create, generate, or distribute content that is illegal, harmful, or violates any laws or regulations</li>
                <li>Generate content that infringes on intellectual property rights, including copyrights and trademarks</li>
                <li>Create content that is defamatory, harassing, abusive, or harmful to others</li>
                <li>Attempt to reverse engineer, decompile, or extract the source code of the application</li>
                <li>Interfere with or disrupt the service, servers, or networks connected to the service</li>
                <li>Use automated systems or scripts to abuse or circumvent service limitations</li>
                <li>Share your account credentials or attempt to access accounts belonging to others</li>
              </ul>
              <p className="text-gray-300 leading-relaxed">
                Violation of these acceptable use policies may result in immediate termination of your account 
                without refund and potential legal action.
              </p>
            </section>

            <section className="space-y-4">
              <h2 className="text-2xl font-semibold text-white">5. Termination Rights</h2>
              <p className="text-gray-300 leading-relaxed">
                You may terminate your account at any time by canceling your subscription and requesting account deletion. 
                We reserve the right to suspend or terminate your account immediately, without notice, if:
              </p>
              <ul className="list-disc list-inside text-gray-300 space-y-2 ml-4">
                <li>You violate these Terms of Service or our Acceptable Use Policy</li>
                <li>You engage in fraudulent, illegal, or harmful activity</li>
                <li>We are required to do so by law or regulation</li>
                <li>Your account has been inactive for an extended period</li>
              </ul>
              <p className="text-gray-300 leading-relaxed">
                Upon termination, your access to the service will be immediately revoked. 
                You may request deletion of your account data, subject to our data retention policies and legal obligations.
              </p>
            </section>

            <section className="space-y-4">
              <h2 className="text-2xl font-semibold text-white">6. Limitation of Liability</h2>
              <p className="text-gray-300 leading-relaxed">
                To the maximum extent permitted by law, ComfyRunner and its operators shall not be liable for any indirect, 
                incidental, special, consequential, or punitive damages, including but not limited to loss of profits, data, 
                use, goodwill, or other intangible losses, resulting from:
              </p>
              <ul className="list-disc list-inside text-gray-300 space-y-2 ml-4">
                <li>Your use or inability to use the service</li>
                <li>Any content generated or created using the service</li>
                <li>Unauthorized access to or alteration of your data</li>
                <li>Third-party conduct or content on the service</li>
                <li>Service interruptions or technical failures</li>
              </ul>
              <p className="text-gray-300 leading-relaxed">
                Our total liability for any claims arising from or related to the service shall not exceed 
                the amount you paid us in the twelve months preceding the claim. Some jurisdictions do not allow 
                the exclusion or limitation of certain damages, so some of the above limitations may not apply to you.
              </p>
            </section>

            <section className="space-y-4">
              <h2 className="text-2xl font-semibold text-white">7. Changes to Terms</h2>
              <p className="text-gray-300 leading-relaxed">
                We reserve the right to modify these Terms of Service at any time. We will notify users of material changes 
                by email or through a notice on the service. Your continued use of ComfyRunner after such modifications 
                constitutes acceptance of the updated Terms.
              </p>
            </section>

            <section className="space-y-4 pt-8 border-t border-gray-800">
              <p className="text-gray-400 text-sm">
                If you have any questions about these Terms of Service, please contact us through the contact information 
                provided in your account settings or on our website.
              </p>
            </section>
          </div>
        </div>
      </div>
    </div>
  )
}
