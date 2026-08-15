---
trigger: always_on
---

# Rule: Maintain High-Level Architecture Documentation

For the benefit of future developers and AI agents, you must ensure that the high-level architecture and purpose of the Pasto application are kept up to date.

## Requirements

1. **Document Architectural Changes**:
   - Whenever you make changes that impact the system architecture (such as adding new services, changing API routing/proxies in [Caddyfile](file:///Users/nathan/Local/pasto/Caddyfile), introducing new database tables/relationships, modifying the docker-compose setup, or altering the development environment flow), you MUST update the [ARCHITECTURE.md](file:///Users/nathan/Local/pasto/ARCHITECTURE.md) file at the project root.
   
2. **Key Information to Maintain in [ARCHITECTURE.md](file:///Users/nathan/Local/pasto/ARCHITECTURE.md)**:
   - **System Design & Flow**: Update the architecture diagram (Mermaid) to reflect any structural changes.
   - **Component Tech Stack & Ports**: Keep ports, technology updates (like language/framework upgrades), and directory locations current.
   - **Service Mappings**: Document new subdomains, paths, proxy configurations, or configuration files.
   - **Database Setup**: Document schema modifications or database transitions.

3. **Verify Information Integrity**:
   - Make sure all links in the documentation use correct relative file URLs or standard markdown formats.
   - Ensure the description of the app's purpose remains clear, accurate, and concise.
