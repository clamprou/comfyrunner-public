'use client'

import { useEffect, useState } from 'react'
import Button from '@/components/Button'

function getDownloadUrl(platform: string): string {
  switch (platform) {
    case 'windows':
      return process.env.NEXT_PUBLIC_DOWNLOAD_URL_WINDOWS || '#'
    case 'mac':
      return process.env.NEXT_PUBLIC_DOWNLOAD_URL_MAC || '#'
    case 'linux':
      return process.env.NEXT_PUBLIC_DOWNLOAD_URL_LINUX || '#'
    default:
      return '#'
  }
}

export default function DownloadPage() {
  const [os, setOs] = useState<string>('unknown')
  const [downloadUrl, setDownloadUrl] = useState<string>('#')

  useEffect(() => {
    // Detect OS
    const userAgent = navigator.userAgent || navigator.vendor || (window as any).opera
    let detectedOs = 'unknown'

    if (/Win64|Win32|Windows/i.test(userAgent)) {
      detectedOs = 'windows'
    } else if (/Mac|Macintosh|macOS/i.test(userAgent)) {
      detectedOs = 'mac'
    } else if (/Linux/i.test(userAgent)) {
      detectedOs = 'linux'
    }

    setOs(detectedOs)
    setDownloadUrl(getDownloadUrl(detectedOs))
  }, [])

  const getOsIcon = (osName: string) => {
    switch (osName) {
      case 'windows':
        return (
          <svg className="w-16 h-16" fill="currentColor" viewBox="0 0 24 24">
            <path d="M3 12V6.75l6-1.32v6.48L3 12zm17-9v8.75l-10 .15V5.21L20 3zM3 13l6 .09v6.81l-6-1.15V13zm17 .25V22l-10-1.8v-7.15l10 .15z"/>
          </svg>
        )
      case 'mac':
        return (
          <svg className="w-16 h-16" fill="currentColor" viewBox="0 0 24 24">
            <path d="M18.71 19.5c-.83 1.24-1.71 2.45-3.05 2.47-1.34.03-1.77-.79-3.29-.79-1.53 0-2 .77-3.27.82-1.31.05-2.3-1.32-3.14-2.53C4.25 17 2.94 12.45 4.7 9.39c.87-1.52 2.43-2.48 4.12-2.51 1.28-.02 2.5.87 3.29.87.78 0 2.26-1.07 3.81-.91.65.03 2.47.26 3.64 1.98-.09.06-2.17 1.28-2.15 3.81.03 3.02 2.65 4.03 2.68 4.04-.03.07-.42 1.44-1.38 2.83M13 3.5c.73-.83 1.94-1.46 2.94-1.5.13 1.17-.34 2.35-1.04 3.19-.69.85-1.83 1.51-2.95 1.42-.15-1.15.41-2.35 1.05-3.11z"/>
          </svg>
        )
      case 'linux':
        return (
          <svg className="w-16 h-16" fill="currentColor" viewBox="0 0 24 24">
            <path d="M12.504 0c-.155 0-.315.008-.48.021-4.226.333-3.105 4.807-3.17 6.298-.076 1.092-.3 1.953-1.05 3.02-.885 1.051-2.127 2.75-2.716 4.521-.278.832-.41 1.684-.287 2.489a.424.424 0 00-.11.135c-.26.204-.45.557-.678 1.061-.186.402-.3.93-.372 1.493-.036.282-.058.564-.095.861-.019.149-.036.3-.05.451-.03.315-.06.63-.06.951 0 3.173 2.778 5.484 5.93 5.484 3.152 0 5.93-2.311 5.93-5.484 0-.186-.01-.37-.025-.554-.003-.03-.008-.06-.01-.09.004-.05.008-.1.012-.15.01-.13.02-.26.02-.39 0-1.304-.31-2.64-1.05-3.93-.885-1.52-2.586-3.315-3.716-4.521-.3-.321-.585-.6-.855-.861-.03-.03-.06-.06-.09-.09-.045-.03-.075-.06-.12-.09-.015-.015-.03-.023-.045-.03-.06-.045-.12-.075-.195-.12-.03-.015-.06-.03-.09-.045-.06-.03-.12-.06-.195-.075-.015 0-.03-.008-.045-.008-.06-.015-.12-.015-.18-.03-.405-.06-.93-.12-1.47-.135C12.66.008 12.582 0 12.504 0zm.321 9.75c.795 0 1.44.645 1.44 1.44s-.645 1.44-1.44 1.44-1.44-.645-1.44-1.44.645-1.44 1.44-1.44z"/>
          </svg>
        )
      default:
        return (
          <svg className="w-16 h-16" fill="currentColor" viewBox="0 0 24 24">
            <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8z"/>
          </svg>
        )
    }
  }

  const getOsName = (osName: string) => {
    switch (osName) {
      case 'windows':
        return 'Windows'
      case 'mac':
        return 'macOS'
      case 'linux':
        return 'Linux'
      default:
        return 'Your Operating System'
    }
  }

  const downloadOptions = [
    { name: 'Windows', os: 'windows', url: getDownloadUrl('windows'), description: 'Windows 10/11 (64-bit)', comingSoon: false },
    { name: 'macOS', os: 'mac', url: getDownloadUrl('mac'), description: 'macOS 11.0 or later', comingSoon: true },
    { name: 'Linux', os: 'linux', url: getDownloadUrl('linux'), description: 'AppImage for Linux', comingSoon: true },
  ]

  const isComingSoon = (osName: string) => osName === 'mac' || osName === 'linux'

  return (
    <div className="min-h-screen py-20">
      <div className="container mx-auto px-4 sm:px-6 lg:px-8">
        <div className="max-w-4xl mx-auto">
          <div className="text-center mb-16">
            <h1 className="text-4xl md:text-5xl font-bold mb-4">
              Download ComfyRunner
            </h1>
            <p className="text-xl text-gray-400">
              Get started with AI workflow automation in minutes
            </p>
          </div>

          {/* Detected OS Download */}
          {os !== 'unknown' && (
            <div className="mb-12 p-8 rounded-2xl bg-gradient-to-r from-blue-900/30 to-purple-900/30 border border-blue-800/50 text-center">
              <div className="flex justify-center mb-4 text-blue-400">
                {getOsIcon(os)}
              </div>
              <h2 className="text-2xl font-semibold mb-2">
                Download for {getOsName(os)}
              </h2>
              <p className="text-gray-400 mb-6">
                {isComingSoon(os)
                  ? `${getOsName(os)} support is coming soon. Check back later or download for Windows.`
                  : `We detected you're using ${getOsName(os)}. Click below to download the latest version.`}
              </p>
              <Button
                href={isComingSoon(os) ? undefined : downloadUrl}
                size="lg"
                variant="primary"
                className="mx-auto"
                disabled={isComingSoon(os)}
              >
                {isComingSoon(os) ? 'Coming soon' : `Download for ${getOsName(os)}`}
              </Button>
            </div>
          )}

          {/* All Download Options */}
          <div className="mb-8">
            <h2 className="text-2xl font-semibold mb-6 text-center">
              Or choose your platform
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {downloadOptions.map((option) => (
                <div
                  key={option.os}
                  className={`p-6 rounded-xl border ${
                    os === option.os
                      ? 'border-blue-500 bg-gray-900/50'
                      : 'border-gray-800 bg-gray-900/30'
                  } hover:border-gray-700 transition-all`}
                >
                  <div className="flex justify-center mb-4 text-gray-400">
                    {getOsIcon(option.os)}
                  </div>
                  <h3 className="text-xl font-semibold mb-2 text-center">
                    {option.name}
                  </h3>
                  <p className="text-gray-400 text-sm text-center mb-4">
                    {option.description}
                  </p>
                  <Button
                    href={option.comingSoon ? undefined : option.url}
                    variant={os === option.os ? 'primary' : 'outline'}
                    size="sm"
                    className="w-full"
                    disabled={option.comingSoon}
                  >
                    {option.comingSoon ? 'Coming soon' : 'Download'}
                  </Button>
                </div>
              ))}
            </div>
          </div>

          {/* System Requirements */}
          <div className="mt-12 p-6 rounded-xl bg-gray-900/30 border border-gray-800">
            <h3 className="text-xl font-semibold mb-4">System Requirements</h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm text-gray-400">
              <div>
                <h4 className="text-white font-medium mb-2">Windows</h4>
                <ul className="space-y-1">
                  <li>• Windows 10/11 (64-bit)</li>
                  <li>• 4GB RAM minimum</li>
                  <li>• 500MB free disk space</li>
                </ul>
              </div>
              <div>
                <h4 className="text-white font-medium mb-2">macOS</h4>
                <ul className="space-y-1">
                  <li>• macOS 11.0 or later</li>
                  <li>• 4GB RAM minimum</li>
                  <li>• 500MB free disk space</li>
                </ul>
              </div>
              <div>
                <h4 className="text-white font-medium mb-2">Linux</h4>
                <ul className="space-y-1">
                  <li>• Most modern distributions</li>
                  <li>• 4GB RAM minimum</li>
                  <li>• 500MB free disk space</li>
                </ul>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
