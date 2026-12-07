import { Link } from "react-router-dom";
import { Layout } from "../components/Layout";

export function NotFoundPage() {
  return (
    <Layout>
      <div className="card stack" style={{ maxWidth: "600px", margin: "2rem auto" }}>
        <h1>Page Not Found (404)</h1>
        <p className="muted" style={{ margin: 0 }}>
          The campus page or location URL you requested does not exist.
        </p>
        <div>
          <Link to="/" className="btn btn-primary">
            Return to Campus Selector
          </Link>
        </div>
      </div>
    </Layout>
  );
}
