'use client'

import Link from 'next/link'
import Image from 'next/image'

export default function Logo() {
  return (
    <Link href="/" className="flex items-center gap-2">
      <Image
        src="/comfyrunner.png"
        alt="ComfyRunner"
        width={32}
        height={32}
        className="h-8 w-8 object-contain"
      />
      <div className="flex items-baseline gap-2">
        <span className="text-xl font-semibold">ComfyRunner</span>
        <span className="text-xs text-gray-400">by Brousla</span>
      </div>
    </Link>
  )
}
