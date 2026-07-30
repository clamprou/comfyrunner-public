export const metadata = {
  title: 'About Us - ComfyRunner',
  description: 'Learn about ComfyRunner and Brousla - our mission, values, and team dedicated to making AI workflow automation accessible to everyone.',
}

export default function AboutPage() {
  return (
    <div className="min-h-screen py-20">
      <div className="container mx-auto px-4 sm:px-6 lg:px-8">
        <div className="max-w-4xl mx-auto">
          <h1 className="text-4xl md:text-5xl font-bold mb-4">About Us</h1>
          <p className="text-gray-400 text-sm mb-12">Learn more about ComfyRunner and the team behind it</p>

          <div className="prose prose-invert max-w-none space-y-8">
            <section className="space-y-4">
              <h2 className="text-2xl font-semibold text-white">Our Mission</h2>
              <p className="text-gray-300 leading-relaxed">
                We believe that powerful AI tools should be accessible to everyone, regardless of technical expertise. 
                Our mission is to democratize AI workflow automation by creating intuitive, user-friendly tools that empower creators, 
                artists, and professionals to bring their ideas to life without the complexity traditionally associated with AI technology.
              </p>
              <p className="text-gray-300 leading-relaxed">
                ComfyRunner represents our commitment to making AI workflow creation simple, fast, and secure. We're building a 
                platform where creativity meets technology, enabling users to focus on what matters most—their creative vision—while 
                we handle the technical complexity behind the scenes.
              </p>
            </section>

            <section className="space-y-4">
              <h2 className="text-2xl font-semibold text-white">Our Values</h2>
              <div className="space-y-6">
                <div>
                  <h3 className="text-xl font-semibold text-white mb-2">Simplicity</h3>
                  <p className="text-gray-300 leading-relaxed">
                    We believe that powerful tools don't have to be complicated. Our interface is designed to be intuitive, 
                    allowing users to create sophisticated AI workflows without writing code or navigating complex technical documentation.
                  </p>
                </div>
                <div>
                  <h3 className="text-xl font-semibold text-white mb-2">Privacy & Security</h3>
                  <p className="text-gray-300 leading-relaxed">
                    Your data and workflows belong to you. We've built ComfyRunner with privacy at its core, ensuring that 
                    your workflows can run locally on your machine without sending sensitive data to our servers. When you do 
                    choose to use cloud features, we protect your information with industry-standard security practices.
                  </p>
                </div>
                <div>
                  <h3 className="text-xl font-semibold text-white mb-2">Innovation</h3>
                  <p className="text-gray-300 leading-relaxed">
                    We're constantly exploring new ways to make AI workflow automation more powerful and accessible. We stay 
                    at the forefront of AI technology, integrating the latest advancements while maintaining the simplicity our 
                    users expect.
                  </p>
                </div>
                <div>
                  <h3 className="text-xl font-semibold text-white mb-2">User-Centric Design</h3>
                  <p className="text-gray-300 leading-relaxed">
                    Every feature we build starts with understanding our users' needs. We listen to feedback, iterate on our 
                    designs, and prioritize features that provide real value to the creative community we serve.
                  </p>
                </div>
              </div>
            </section>

            <section className="space-y-4">
              <h2 className="text-2xl font-semibold text-white">What We Do</h2>
              <p className="text-gray-300 leading-relaxed">
                ComfyRunner is a desktop application that enables you to create, manage, and execute AI workflows using ComfyUI. 
                Our platform provides:
              </p>
              <ul className="list-disc list-inside text-gray-300 space-y-2 ml-4">
                <li><strong>Intuitive Workflow Creation:</strong> Build complex AI workflows through an easy-to-use interface without coding</li>
                <li><strong>Workflow Management:</strong> Organize, schedule, and manage multiple AI projects from a single dashboard</li>
                <li><strong>AI-Powered Features:</strong> Generate workflow prompts and content using advanced AI models</li>
                <li><strong>Secure & Reliable:</strong> Enterprise-grade security with reliable infrastructure to keep your projects running smoothly</li>
              </ul>
              <p className="text-gray-300 leading-relaxed">
                Whether you're creating images, generating videos, or building complex multi-step AI processes, ComfyRunner 
                provides the tools you need to turn your creative ideas into reality.
              </p>
            </section>

            <section className="space-y-4">
              <h2 className="text-2xl font-semibold text-white">Our Team</h2>
              <p className="text-gray-300 leading-relaxed">
                We are a team of 1 passionate developer, designer, and AI enthusiast dedicated to making advanced AI 
                technology accessible to everyone. We combine deep technical expertise with a focus on user experience, 
                creating tools that bridge the gap between powerful AI capabilities and practical, everyday use.
              </p>
              <p className="text-gray-300 leading-relaxed">
                We're committed to building a product that serves the 
                creative community and empowers users to achieve their goals.
              </p>
              <p className="text-gray-300 leading-relaxed">
                We're always looking for talented individuals who share our passion for making AI accessible. If you're 
                interested in joining our team, please reach out through our contact page.
              </p>
            </section>

            <section className="space-y-4 pt-8 border-t border-gray-800">
              <p className="text-gray-400 text-sm">
                Have questions about ComfyRunner or want to learn more? We'd love to hear from you. 
                Visit our <a href="/contact" className="text-blue-400 hover:text-blue-300 underline">contact page</a> to get in touch.
              </p>
            </section>
          </div>
        </div>
      </div>
    </div>
  )
}
