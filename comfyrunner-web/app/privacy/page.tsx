export const metadata = {
  title: 'Privacy Policy - ComfyRunner',
  description: 'Privacy Policy for ComfyRunner AI workflow automation platform.',
}

export default function PrivacyPage() {
  return (
    <div className="min-h-screen py-20">
      <div className="container mx-auto px-4 sm:px-6 lg:px-8">
        <div className="max-w-4xl mx-auto">
          <h1 className="text-4xl md:text-5xl font-bold mb-4">Privacy Policy</h1>
          <p className="text-gray-400 text-sm mb-12">Last updated: {new Date().toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' })}</p>

          <div className="prose prose-invert max-w-none space-y-8">
            <section className="space-y-4">
              <h2 className="text-2xl font-semibold text-white">1. Introduction</h2>
              <p className="text-gray-300 leading-relaxed">
                At ComfyRunner, we are committed to protecting your privacy. This Privacy Policy explains how we collect, 
                use, and protect your personal information when you use our service. We believe in transparency about data practices 
                and giving you control over your information.
              </p>
            </section>

            <section className="space-y-4">
              <h2 className="text-2xl font-semibold text-white">2. Information We Collect</h2>
              <p className="text-gray-300 leading-relaxed">
                We collect the following types of information to provide and improve our service:
              </p>
              
              <h3 className="text-xl font-semibold text-white mt-6">Account Information</h3>
              <ul className="list-disc list-inside text-gray-300 space-y-2 ml-4">
                <li><strong>Email address:</strong> Required for account creation, authentication, and important service communications</li>
                <li><strong>Account metadata:</strong> User ID, email verification status, account creation and update timestamps</li>
              </ul>

              <h3 className="text-xl font-semibold text-white mt-6">Usage Information</h3>
              <ul className="list-disc list-inside text-gray-300 space-y-2 ml-4">
                <li><strong>Usage counts:</strong> Number of trial workflows used, monthly workflows executed, and billing period tracking</li>
                <li><strong>Subscription metadata:</strong> Subscription plan, status, billing period dates, and payment information synced from our payment provider</li>
              </ul>

              <h3 className="text-xl font-semibold text-white mt-6">Workflow Content</h3>
              <p className="text-gray-300 leading-relaxed">
                <strong>Important:</strong> We do not automatically collect or store the content of your workflows. 
                Workflow files are only stored on our servers if you explicitly choose to upload or save them through the application's 
                workflow storage features. Most workflows execute locally on your machine and are never sent to our servers.
              </p>
            </section>

            <section className="space-y-4">
              <h2 className="text-2xl font-semibold text-white">3. How We Use Your Information</h2>
              <p className="text-gray-300 leading-relaxed">
                We use the information we collect for the following purposes:
              </p>
              <ul className="list-disc list-inside text-gray-300 space-y-2 ml-4">
                <li>To provide, maintain, and improve our service</li>
                <li>To authenticate your identity and secure your account</li>
                <li>To track usage limits and enforce subscription tier restrictions</li>
                <li>To process payments and manage your subscription</li>
                <li>To send you important service-related communications, such as email verification, account updates, and billing notifications</li>
                <li>To respond to your inquiries and provide customer support</li>
                <li>To detect and prevent fraud, abuse, or illegal activity</li>
              </ul>
              <p className="text-gray-300 leading-relaxed">
                We do not sell, rent, or share your personal information with third parties for their marketing purposes.
              </p>
            </section>

            <section className="space-y-4">
              <h2 className="text-2xl font-semibold text-white">4. Third-Party Services</h2>
              <p className="text-gray-300 leading-relaxed">
                We use the following third-party services to operate ComfyRunner. Each service processes your data according to 
                their own privacy policies and terms of service:
              </p>

              <h3 className="text-xl font-semibold text-white mt-6">Payment Provider: Stripe</h3>
              <p className="text-gray-300 leading-relaxed">
                We use Stripe to process subscription payments and manage billing. Stripe collects and processes your payment 
                information, including credit card details and billing address. We receive subscription status and billing metadata 
                from Stripe to manage your account. Stripe's privacy policy: <a href="https://stripe.com/privacy" target="_blank" rel="noopener noreferrer" className="text-blue-400 hover:text-blue-300 underline">https://stripe.com/privacy</a>
              </p>

              <h3 className="text-xl font-semibold text-white mt-6">Email Delivery: Resend</h3>
              <p className="text-gray-300 leading-relaxed">
                We use Resend to send transactional emails, including email verification messages, password reset emails, 
                and account notifications. Resend processes your email address and message content to deliver these communications. 
                Resend's privacy policy: <a href="https://resend.com/legal/privacy-policy" target="_blank" rel="noopener noreferrer" className="text-blue-400 hover:text-blue-300 underline">https://resend.com/legal/privacy-policy</a>
              </p>

              <h3 className="text-xl font-semibold text-white mt-6">Authentication Provider: Google OAuth</h3>
              <p className="text-gray-300 leading-relaxed">
                If you choose to sign in with Google, Google OAuth is used to authenticate your identity. Google shares your 
                email address and basic profile information with us to create and manage your account. Google's privacy policy: 
                <a href="https://policies.google.com/privacy" target="_blank" rel="noopener noreferrer" className="text-blue-400 hover:text-blue-300 underline"> https://policies.google.com/privacy</a>
              </p>

              <h3 className="text-xl font-semibold text-white mt-6">AI Service Providers: OpenAI and Compatible Services</h3>
              <p className="text-gray-300 leading-relaxed">
                When you use AI-powered features, we may send your workflow prompts and generation requests to AI service providers 
                such as OpenAI or compatible services (like vLLM or RunPod instances). These services process your prompts to generate 
                workflow content. We do not share your personal account information with AI service providers beyond what is necessary 
                to process your requests. OpenAI's privacy policy: <a href="https://openai.com/privacy" target="_blank" rel="noopener noreferrer" className="text-blue-400 hover:text-blue-300 underline">https://openai.com/privacy</a>
              </p>
            </section>

            <section className="space-y-4">
              <h2 className="text-2xl font-semibold text-white">5. Local Workflow Execution</h2>
              <p className="text-gray-300 leading-relaxed">
                <strong>Important Privacy Feature:</strong> Many ComfyRunner workflows execute entirely on your local machine 
                through your ComfyUI installation. When workflows run locally:
              </p>
              <ul className="list-disc list-inside text-gray-300 space-y-2 ml-4">
                <li>Workflow content, input images, and generated outputs remain on your device</li>
                <li>No workflow data is transmitted to our servers during local execution</li>
                <li>We only track usage counts (number of workflows executed) for subscription management</li>
                <li>Local workflow files are never automatically collected or uploaded</li>
              </ul>
              <p className="text-gray-300 leading-relaxed">
                Workflow content is only stored on our servers if you explicitly choose to save or upload workflows 
                through the application's workflow storage features.
              </p>
            </section>

            <section className="space-y-4">
              <h2 className="text-2xl font-semibold text-white">6. Data Security</h2>
              <p className="text-gray-300 leading-relaxed">
                We implement appropriate technical and organizational measures to protect your personal information against 
                unauthorized access, alteration, disclosure, or destruction. This includes:
              </p>
              <ul className="list-disc list-inside text-gray-300 space-y-2 ml-4">
                <li>Encryption of passwords using industry-standard hashing algorithms</li>
                <li>Secure transmission of data over HTTPS</li>
                <li>Regular security assessments and updates</li>
                <li>Access controls limiting employee access to personal information</li>
              </ul>
              <p className="text-gray-300 leading-relaxed">
                However, no method of transmission over the internet or electronic storage is 100% secure. 
                While we strive to protect your information, we cannot guarantee absolute security.
              </p>
            </section>

            <section className="space-y-4">
              <h2 className="text-2xl font-semibold text-white">7. Your Rights</h2>
              <p className="text-gray-300 leading-relaxed">
                You have the following rights regarding your personal information:
              </p>
              <ul className="list-disc list-inside text-gray-300 space-y-2 ml-4">
                <li><strong>Access:</strong> You can access your account information through your account settings</li>
                <li><strong>Correction:</strong> You can update your email address and other account information at any time</li>
                <li><strong>Deletion:</strong> You can request deletion of your account and associated data</li>
                <li><strong>Export:</strong> You can request a copy of your personal data</li>
                <li><strong>Opt-out:</strong> You can unsubscribe from non-essential emails through your account settings</li>
              </ul>
              <p className="text-gray-300 leading-relaxed">
                To exercise these rights, please contact us through the contact information provided in your account settings.
              </p>
            </section>

            <section className="space-y-4">
              <h2 className="text-2xl font-semibold text-white">8. Data Retention</h2>
              <p className="text-gray-300 leading-relaxed">
                We retain your personal information for as long as your account is active or as needed to provide you with our service. 
                After you delete your account, we may retain certain information as required by law or for legitimate business purposes, 
                such as preventing fraud or resolving disputes. We will delete or anonymize your personal information within a reasonable 
                time after account deletion, subject to legal obligations.
              </p>
            </section>

            <section className="space-y-4">
              <h2 className="text-2xl font-semibold text-white">9. Changes to This Privacy Policy</h2>
              <p className="text-gray-300 leading-relaxed">
                We may update this Privacy Policy from time to time to reflect changes in our practices or for legal, 
                operational, or regulatory reasons. We will notify you of material changes by email or through a notice on the service. 
                Your continued use of ComfyRunner after such modifications constitutes acceptance of the updated Privacy Policy.
              </p>
            </section>

            <section className="space-y-4 pt-8 border-t border-gray-800">
              <p className="text-gray-400 text-sm">
                If you have any questions about this Privacy Policy or our data practices, please contact us through the 
                contact information provided in your account settings or on our website.
              </p>
            </section>
          </div>
        </div>
      </div>
    </div>
  )
}
