import os
import openai
from git import Repo
import json
from datetime import datetime
from typing import Dict, List, Optional
import subprocess

class CodeReviewAgent:
    def __init__(self, openai_api_key: str, model: str = "gpt-4"):
        """
        Initialize the Code Review Agent
        
        Args:
            openai_api_key: OpenAI API key
            model: OpenAI model to use (default: gpt-4)
        """
        openai.api_key = openai_api_key
        self.model = model
        self.review_results = []
        
    def analyze_code(self, code: str, file_path: str) -> Dict:
        """
        Analyze code using OpenAI for code review
        
        Args:
            code: The code to analyze
            file_path: Path to the file being analyzed
            
        Returns:
            Dictionary containing review results
        """
        prompt = f"""
        Perform a comprehensive code review for the following code from {file_path}:
        
        {code}
        
        Provide a detailed review including:
        1. Code quality assessment
        2. Potential bugs or issues
        3. Security vulnerabilities
        4. Performance optimizations
        5. Best practices violations
        6. Suggested improvements
        
        Return the response in JSON format with the following structure:
        {{
            "file": "filename",
            "issues_found": number,
            "issues": [
                {{
                    "type": "bug|security|performance|style|best_practice",
                    "severity": "high|medium|low",
                    "description": "detailed description",
                    "line": "line number or range",
                    "suggestion": "how to fix it"
                }}
            ],
            "overall_assessment": "summary of the review",
            "score": "score out of 10"
        }}
        """
        
        try:
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert code reviewer. Provide detailed, constructive feedback."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1
            )
            
            review_data = json.loads(response.choices[0].message.content)
            return review_data
            
        except Exception as e:
            print(f"Error analyzing code: {e}")
            return {
                "file": file_path,
                "issues_found": 0,
                "issues": [],
                "overall_assessment": f"Error during analysis: {str(e)}",
                "score": "N/A"
            }
    
    def generate_commit_message(self, changes: List[Dict]) -> str:
        """
        Generate a meaningful commit message based on code changes
        
        Args:
            changes: List of changes with file paths and change types
            
        Returns:
            Generated commit message
        """
        change_summary = "\n".join([f"- {change['file']}: {change['type']}" for change in changes])
        
        prompt = f"""
        Based on the following code changes, generate a clear, concise, and meaningful commit message
        that follows conventional commit format (feat, fix, docs, style, refactor, test, chore):
        
        Changes:
        {change_summary}
        
        Provide only the commit message without any additional text. The message should be:
        - Descriptive but concise
        - Follow conventional commit format
        - Include scope if appropriate
        - Be helpful for future reference
        
        Example format: "feat(auth): add password reset functionality"
        """
        
        try:
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an expert at writing meaningful commit messages."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            print(f"Error generating commit message: {e}")
            return "chore: code changes and improvements"
    
    def write_review_to_markdown(self, review_data: List[Dict], output_path: str = "code_review.md"):
        """
        Write code review results to a markdown file
        
        Args:
            review_data: List of review results from analyze_code
            output_path: Path to output markdown file
        """
        try:
            with open(output_path, 'w', encoding='utf-8') as md_file:
                # Header
                md_file.write("# Code Review Report\n\n")
                md_file.write(f"**Generated on:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                
                # Summary
                total_issues = sum(review['issues_found'] for review in review_data)
                md_file.write("## Summary\n\n")
                md_file.write(f"**Total files reviewed:** {len(review_data)}\n")
                md_file.write(f"**Total issues found:** {total_issues}\n\n")
                
                # Detailed review per file
                md_file.write("## Detailed Review\n\n")
                
                for review in review_data:
                    md_file.write(f"### File: {review['file']}\n\n")
                    md_file.write(f"**Overall assessment:** {review['overall_assessment']}\n")
                    md_file.write(f"**Score:** {review['score']}/10\n")
                    md_file.write(f"**Issues found:** {review['issues_found']}\n\n")
                    
                    if review['issues']:
                        md_file.write("#### Issues:\n\n")
                        md_file.write("| Type | Severity | Description | Line | Suggestion |\n")
                        md_file.write("|------|----------|-------------|------|------------|\n")
                        
                        for issue in review['issues']:
                            md_file.write(f"| {issue['type']} | {issue['severity']} | {issue['description']} | {issue['line']} | {issue['suggestion']} |\n")
                        md_file.write("\n")
                    
                    md_file.write("---\n\n")
                
                # Recommendations
                md_file.write("## Overall Recommendations\n\n")
                md_file.write("1. **Address critical issues first** - Focus on high severity bugs and security vulnerabilities\n")
                md_file.write("2. **Follow best practices** - Implement suggested improvements for code quality\n")
                md_file.write("3. **Consider performance** - Optimize where suggested for better efficiency\n")
                md_file.write("4. **Maintain consistency** - Ensure coding style is uniform across the codebase\n\n")
                
            print(f"Review written to: {output_path}")
            
        except Exception as e:
            print(f"Error writing markdown file: {e}")
    
    def review_directory(self, directory_path: str, extensions: List[str] = None):
        """
        Review all code files in a directory
        
        Args:
            directory_path: Path to directory to review
            extensions: List of file extensions to include (default: ['.py', '.js', '.java', '.cpp', '.c', '.go'])
        """
        if extensions is None:
            extensions = ['.py', '.js', '.java', '.cpp', '.c', '.go', '.ts', '.rs']
        
        self.review_results = []
        changes = []
        
        print(f"Starting code review for directory: {directory_path}")
        
        for root, _, files in os.walk(directory_path):
            for file in files:
                if any(file.endswith(ext) for ext in extensions):
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            code = f.read()
                        
                        print(f"Reviewing: {file_path}")
                        review = self.analyze_code(code, file_path)
                        self.review_results.append(review)
                        
                        changes.append({
                            'file': file_path,
                            'type': 'modified' if review['issues_found'] > 0 else 'no changes'
                        })
                        
                    except Exception as e:
                        print(f"Error reading file {file_path}: {e}")
        
        # Generate commit message
        commit_message = self.generate_commit_message(changes)
        print(f"\nSuggested commit message: {commit_message}")
        
        # Write to markdown
        self.write_review_to_markdown(self.review_results)
        
        return self.review_results, commit_message
    
    def get_git_diff(self, repo_path: str = '.') -> List[Dict]:
        """
        Get git diff for staged changes
        
        Args:
            repo_path: Path to git repository
            
        Returns:
            List of changed files with diff information
        """
        try:
            repo = Repo(repo_path)
            changes = []
            
            for item in repo.index.diff(None):
                changes.append({
                    'file': item.a_path,
                    'change_type': 'modified' if item.change_type == 'M' else 'added',
                    'diff': item.diff
                })
            
            return changes
            
        except Exception as e:
            print(f"Error getting git diff: {e}")
            return []

# Example usage and main function
def main():
    # Initialize the agent with your OpenAI API key
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key:
        print("Please set OPENAI_API_KEY environment variable")
        return
    
    agent = CodeReviewAgent(api_key)
    
    # Review current directory
    review_results, commit_message = agent.review_directory('.')
    
    print("\nCode review completed!")
    print(f"Total files reviewed: {len(review_results)}")
    print(f"Total issues found: {sum(r['issues_found'] for r in review_results)}")
    print(f"Suggested commit message: {commit_message}")

if __name__ == "__main__":
    main()