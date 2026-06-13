# Contributing to Visual Product Search Engine

Thank you for your interest in contributing! This document provides guidelines and instructions for contributing to this project.

## 🎯 Code of Conduct

- Be respectful and inclusive
- Focus on the code, not the person
- Help each other learn and grow

## 🐛 Reporting Issues

When reporting issues, please include:

- **Clear title** - Summarize the problem
- **Detailed description** - What did you expect vs. what happened?
- **Steps to reproduce** - How can we replicate the issue?
- **Screenshots/logs** - Attach relevant error messages
- **Environment** - Python version, OS, PostgreSQL version, etc.

**Example:**
```
Title: Image upload fails with 500 error

Description:
When uploading images larger than 5MB, the API returns a 500 error.

Expected: Should reject with 413 (Payload Too Large) and clear message
Actual: 500 Internal Server Error with generic message

Environment:
- Python 3.11.1
- FastAPI 0.109.0
- Windows 11
```

## 💡 Feature Requests

Suggest new features by opening an issue with:
- **Use case** - Why would this be useful?
- **Implementation idea** - How should it work?
- **Mockups/examples** - Visual aids if applicable

## 🔧 Development Setup

```bash
# Clone repository
git clone https://github.com/yourusername/visual-search-engine.git
cd visual-search-engine

# Create feature branch
git checkout -b feature/your-feature-name

# Follow setup instructions in README.md
```

## 📝 Coding Standards

### Python (Backend)

```python
# Follow PEP 8
# Use type hints
def search_by_text(text: str, top_k: int = 10) -> List[SearchResult]:
    """
    Search by text description.
    
    Args:
        text: Natural language query
        top_k: Number of results
        
    Returns:
        List of similar products
    """
    pass

# Use descriptive variable names
similarity_scores = [0.92, 0.87, 0.81]  # ✓ Good
scores = [0.92, 0.87, 0.81]             # ✗ Vague

# Add docstrings to all functions/classes
```

### JavaScript (Frontend)

```javascript
// Use camelCase
const handleImageUpload = (file) => { }  // ✓ Good
const handle_image_upload = (file) => { } // ✗ Python-style

// Add comments for complex logic
// Normalize embeddings using L2 normalization
const normalized = embeddings.map(e => e / Math.sqrt(...))

// Use const/let, avoid var
const CACHE_SIZE = 100  // Constants in UPPER_CASE
```

## ✅ Pull Request Process

1. **Update from main**
   ```bash
   git fetch origin
   git rebase origin/main
   ```

2. **Make your changes**
   - Keep commits focused and logical
   - Write clear commit messages
   ```bash
   git commit -m "Fix: resolve image upload timeout issue"
   git commit -m "Feat: add text-only search endpoint"
   ```

3. **Test thoroughly**
   ```bash
   # Backend
   pytest backend/tests/
   
   # Frontend
   npm test
   ```

4. **Push to your fork**
   ```bash
   git push origin feature/your-feature-name
   ```

5. **Create Pull Request**
   - Link related issues
   - Describe what changed and why
   - Include screenshots for UI changes

**PR Title Format:**
```
[Type] Short description

Types: Fix, Feat, Docs, Refactor, Perf, Test, Style
Examples:
- Fix: resolve FAISS index loading error
- Feat: add GPU acceleration support
- Docs: update API documentation
```

6. **Address Review Comments**
   - Keep the conversation professional
   - Make requested changes
   - Re-request review

## 🧪 Testing Requirements

- Backend: Unit tests for new functions
- Frontend: Component tests for new features
- Integration: Test full workflows

```bash
# Run all tests
pytest backend/tests/ -v
npm test

# Coverage report
pytest --cov=app backend/tests/
```

## 📚 Documentation

Update documentation if you:
- Add new endpoints
- Change configuration options
- Modify database schema
- Update dependencies

## 🚀 Areas We Need Help With

- [ ] GPU acceleration (CUDA/cuDNN support)
- [ ] Advanced filtering (price, brand, category)
- [ ] Performance optimizations
- [ ] Additional ML models
- [ ] Mobile app development
- [ ] Deployment guides (AWS, GCP, Azure)
- [ ] Internationalization (i18n)

## 📞 Questions?

- Open a discussion in Issues
- Check existing documentation
- Ask in PRs if something is unclear

## 📄 License

By contributing, you agree that your contributions will be licensed under the same MIT License as the project.

---

Thank you for contributing! Every improvement helps. 🙌
