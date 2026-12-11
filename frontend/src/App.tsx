import { Link, Route, Routes } from 'react-router-dom';
import { Shell } from './components/ui';
import { ParticipantApp } from './pages/participant/ParticipantApp';
import { CompanyApp } from './pages/company/CompanyApp';
import { AdminApp } from './pages/admin/AdminApp';

function Home() {
  return (
    <Shell title="Programa de sono">
      <div className="card">
        <h1>Bem-vindo ao INTEGRA Sono</h1>
        <p>
          O acesso a este programa acontece por um link pessoal, enviado pela sua empresa ou pela equipe INTEGRA. Abra o link
          que você recebeu para continuar.
        </p>
        <p className="muted">
          <Link to="/admin">Acesso da equipe INTEGRA</Link>
        </p>
      </div>
    </Shell>
  );
}

function NotFound() {
  return (
    <Shell title="Página não encontrada">
      <div className="card">
        <h1>Página não encontrada</h1>
        <p>O endereço acessado não existe. Confira o link recebido ou volte ao início.</p>
        <Link className="btn" to="/">
          Ir para o início
        </Link>
      </div>
    </Shell>
  );
}

export function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/participante/*" element={<ParticipantApp />} />
      <Route path="/cadastro/*" element={<CompanyApp />} />
      <Route path="/admin/*" element={<AdminApp />} />
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
