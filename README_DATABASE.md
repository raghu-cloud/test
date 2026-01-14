# Jeopardy Indexer with PostgreSQL Integration

This enhanced version of the Jeopardy indexer includes PostgreSQL database integration to track which files have already been indexed, preventing duplicate processing and providing detailed statistics.

## 🚀 Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Set Up PostgreSQL Database

Run the setup script to create the database and configure connection:

```bash
python setup_database.py
```

This will:
- Create the PostgreSQL database
- Set up the necessary tables
- Generate configuration settings
- Test the connection

### 3. Set Environment Variables

After running the setup script, set the environment variables:

```bash
export POSTGRES_HOST=localhost
export POSTGRES_PORT=5432
export POSTGRES_DB=jeopardy_index
export POSTGRES_USER=postgres
export POSTGRES_PASSWORD=your_password
```

Or add them to your shell profile (`.bashrc`, `.zshrc`, etc.) for permanent use.

### 4. Run the Indexer

```bash
python jeopardy_indexer.py
```

## 📊 Features

### Database Tracking
- **Duplicate Prevention**: Automatically skips files that have already been indexed
- **Content Change Detection**: Re-indexes files if their content has changed (using SHA-256 hash)
- **Detailed Logging**: Tracks indexing progress, errors, and statistics
- **Metadata Storage**: Stores file information and Jeopardy-specific data

### Database Tables

#### `indexed_files`
Tracks all indexed files with:
- `filename`: Name of the indexed file
- `file_path`: Full path to the file
- `file_hash`: SHA-256 hash for content change detection
- `file_size`: File size in bytes
- `indexed_at`: Timestamp when file was indexed
- `total_chunks`: Number of chunks/items indexed from the file
- `file_type`: Type of file (json, txt, etc.)
- `metadata`: JSON metadata specific to the file content
- `status`: Processing status (completed, failed, etc.)

#### `indexing_log`
Detailed activity log with:
- `filename`: File being processed
- `action`: Type of action (processing, indexed, removed, etc.)
- `status`: Action status (started, completed, failed)
- `message`: Detailed message
- `chunks_processed`: Number of chunks processed
- `created_at`: Timestamp
- `metadata`: Additional context data

## 🛠 Usage

### Basic Indexing
The indexer now automatically:
1. Checks if files are already indexed
2. Skips already processed files
3. Re-processes files with changed content
4. Logs all activities to the database

### View Statistics
```bash
python view_database_stats.py
```

This provides:
- Overall indexing statistics
- Files by type breakdown
- Recent activity
- Recently indexed files
- Sample file details

### Manual Database Operations

```python
from database_manager import DatabaseManager

# Initialize
db = DatabaseManager()

# Check if file is indexed
is_indexed = db.is_file_indexed("example.json", "/path/to/example.json")

# Mark file as indexed
db.mark_file_as_indexed(
    filename="example.json",
    file_path="/path/to/example.json",
    total_chunks=50,
    file_type="json",
    metadata={"category": "Science", "value": "$200"}
)

# Get statistics
stats = db.get_indexing_stats()
print(f"Total files: {stats['total_files']}")

# Get indexed files
files = db.get_indexed_files(limit=10)

db.close()
```

## 🔧 Configuration

### Environment Variables
- `POSTGRES_HOST`: PostgreSQL server host (default: localhost)
- `POSTGRES_PORT`: PostgreSQL server port (default: 5432)
- `POSTGRES_DB`: Database name (default: jeopardy_index)
- `POSTGRES_USER`: Database username (default: postgres)
- `POSTGRES_PASSWORD`: Database password (required)

### Fallback Mode
If PostgreSQL is not available or not configured, the indexer will:
- Print a warning message
- Continue processing without database tracking
- Process all files (no duplicate detection)

## 📈 Benefits

1. **Efficiency**: Skip already processed files, saving time and resources
2. **Reliability**: Detect content changes and re-process when needed
3. **Monitoring**: Track indexing progress and identify issues
4. **Statistics**: Get insights into your indexing activities
5. **Debugging**: Detailed logs help troubleshoot problems

## 🔍 Monitoring

### Real-time Progress
The indexer shows:
- Files being skipped (already indexed)
- Files being processed (new or changed)
- Batch processing progress
- Database statistics after completion

### Example Output
```
Found 1000 Jeopardy JSON files to process
⏭️  Skipping 069165-3606_jeopardy_beastlycommonbonds_200_4467e3.json (already indexed)
📝 Processing 196722-4852_jeopardy_letsgocruising_600.json
🔄 Processing 214261-5031_jeopardy_thebigsleep_800.json
✅ Batch upserted: 50 items (Total: 150)

🎉 Jeopardy indexing completed!
📊 Total indexed items: 150
📁 Files processed: 3

📊 Database Statistics:
   Total files in database: 847
   Total chunks in database: 42,350
   Files by type:
     json: 847
```

## 🚨 Troubleshooting

### Database Connection Issues
1. Ensure PostgreSQL is running
2. Verify connection parameters
3. Check if database exists
4. Confirm user permissions

### Permission Issues
```sql
-- Grant necessary permissions
GRANT ALL PRIVILEGES ON DATABASE jeopardy_index TO your_user;
GRANT ALL ON ALL TABLES IN SCHEMA public TO your_user;
```

### Reset Database
If you need to start fresh:
```sql
DROP DATABASE jeopardy_index;
CREATE DATABASE jeopardy_index;
```

Then run `python setup_database.py` again.

## 📝 Notes

- The system uses SHA-256 hashing to detect file content changes
- Database operations are atomic and include error handling
- All timestamps are stored in UTC
- JSON metadata is stored efficiently using PostgreSQL's JSONB type
- Indexes are created on frequently queried columns for performance
