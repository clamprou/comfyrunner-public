import React from 'react'
import { NavLink } from 'react-router-dom'
import SidebarItem from './SidebarItem.jsx'
import { PanelLeftClose, PanelLeftOpen, User } from 'lucide-react'
import { ROUTES, ROUTE_PATHS } from '../../constants/routes.js'

export default function Sidebar({ items, collapsed, onToggleCollapse, disableNavExceptSettings = false }) {
  const preventNav = (e, key) => {
    if (!disableNavExceptSettings) return
    if (key === ROUTES.SETTINGS) return
    e.preventDefault()
  }

  return (
    <div className={`flex-shrink-0 h-full ${collapsed ? 'w-16' : 'w-56'} bg-gray-900 border-r border-gray-800 p-3 flex flex-col transition-all`}>
      <div className="flex items-center justify-end mb-3">
        <button
          className="p-2 rounded-md hover:bg-gray-800 text-gray-300"
          onClick={onToggleCollapse}
          title={collapsed ? 'Expand' : 'Collapse'}
        >
          {collapsed ? <PanelLeftOpen className="h-4 w-4" /> : <PanelLeftClose className="h-4 w-4" />}
        </button>
      </div>

      <div className="flex-1 space-y-4 mt-0">
        <div>
          {!collapsed && <div className="px-2 py-1 text-[10px] uppercase tracking-wide text-gray-500 font-medium">AI Workflows</div>}
          <div className="space-y-1">
            {items.filter((i) => i.group === 'ai').map((item) => (
              <NavLink
                key={item.key}
                to={ROUTE_PATHS[item.key]}
                onClick={(e) => preventNav(e, item.key)}
                end={false}
              >
                {({ isActive }) => (
                  <SidebarItem
                    icon={item.icon}
                    label={item.label}
                    active={isActive}
                    collapsed={collapsed}
                  />
                )}
              </NavLink>
            ))}
          </div>
        </div>

        <div>
          {!collapsed && <div className="px-2 py-1 text-[10px] uppercase tracking-wide text-gray-500 font-medium">Manual Generation</div>}
          <div className="space-y-1">
            {items.filter((i) => i.group === 'manual').map((item) => (
              <NavLink
                key={item.key}
                to={ROUTE_PATHS[item.key]}
                onClick={(e) => preventNav(e, item.key)}
                end={false}
              >
                {({ isActive }) => (
                  <SidebarItem
                    icon={item.icon}
                    label={item.label}
                    active={isActive}
                    collapsed={collapsed}
                  />
                )}
              </NavLink>
            ))}
          </div>
        </div>
      </div>

      <div className="pt-2 border-t border-gray-800 space-y-1">
        <div>
          <NavLink to={ROUTE_PATHS[ROUTES.PROFILE]} onClick={(e) => preventNav(e, ROUTES.PROFILE)}>
            {({ isActive }) => (
              <SidebarItem
                icon={User}
                label="Profile"
                active={isActive}
                collapsed={collapsed}
              />
            )}
          </NavLink>
        </div>
        <div>
          {items.filter((i) => i.group === 'settings').map((item) => (
            <NavLink
              key={item.key}
              to={ROUTE_PATHS[item.key]}
              onClick={(e) => preventNav(e, item.key)}
              end={false}
            >
              {({ isActive }) => (
                <SidebarItem
                  icon={item.icon}
                  label={item.label}
                  active={isActive}
                  collapsed={collapsed}
                />
              )}
            </NavLink>
          ))}
        </div>
      </div>
    </div>
  )
}
