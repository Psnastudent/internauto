import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter, Routes, Route } from 'react-router-dom'
import Layout from './components/Layout.jsx'
import MultiSearch from './pages/MultiSearch.jsx'
import Internshala from './pages/Internshala.jsx'
import EmailSettings from './pages/EmailSettings.jsx'
import GuideSession from './pages/GuideSession.jsx'
import NotFound from './pages/NotFound.jsx'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<MultiSearch />} />
          <Route path="/internshala" element={<Internshala />} />
          <Route path="/email" element={<EmailSettings />} />
          <Route path="/guide/session" element={<GuideSession />} />
          <Route path="*" element={<NotFound />} />
        </Route>
      </Routes>
    </BrowserRouter>
  </React.StrictMode>,
)
