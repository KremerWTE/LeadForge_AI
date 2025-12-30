"""
Communication tracking API endpoints.
"""
from datetime import datetime, date
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from server.database import get_db
from server.models.communication import (
    Contact, CommunicationLog, Task, CadenceSettings,
    EmailTemplate, Sequence, SequenceStep, SequenceEnrollment,
    LeadCommunicationSummary, TaskStatus
)
from server.models.lead import Lead
from server.schemas.communication import (
    ContactCreate, ContactUpdate, ContactResponse,
    CommunicationCreate, CommunicationUpdate, CommunicationResponse,
    TaskCreate, TaskUpdate, TaskComplete, TaskResponse,
    EmailTemplateCreate, EmailTemplateUpdate, EmailTemplateResponse,
    EmailTemplateRender, EmailTemplateRendered,
    CadenceSettingsResponse, CadenceCheck,
    LeadCommunicationSummaryResponse,
    ActivityItem, ActivityTimeline,
    SequenceCreate, SequenceResponse,
    SequenceEnrollmentCreate, SequenceEnrollmentResponse
)

router = APIRouter(prefix="/communication", tags=["communication"])


# ============================================================================
# CONTACTS
# ============================================================================

@router.post("/contacts", response_model=ContactResponse)
async def create_contact(
    data: ContactCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new contact for a lead."""
    # Verify lead exists
    lead = await db.get(Lead, data.lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    # If this is primary, unset other primaries
    if data.is_primary:
        await db.execute(
            select(Contact).where(
                Contact.lead_id == data.lead_id,
                Contact.is_primary == True
            )
        )
        result = await db.execute(
            select(Contact).where(Contact.lead_id == data.lead_id, Contact.is_primary == True)
        )
        for contact in result.scalars():
            contact.is_primary = False

    contact = Contact(**data.model_dump())
    db.add(contact)
    await db.commit()
    await db.refresh(contact)
    return contact


@router.get("/contacts/{contact_id}", response_model=ContactResponse)
async def get_contact(
    contact_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get a contact by ID."""
    contact = await db.get(Contact, contact_id)
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    return contact


@router.patch("/contacts/{contact_id}", response_model=ContactResponse)
async def update_contact(
    contact_id: UUID,
    data: ContactUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update a contact."""
    contact = await db.get(Contact, contact_id)
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    # If setting as primary, unset others
    if data.is_primary:
        result = await db.execute(
            select(Contact).where(
                Contact.lead_id == contact.lead_id,
                Contact.is_primary == True,
                Contact.id != contact_id
            )
        )
        for other in result.scalars():
            other.is_primary = False

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(contact, key, value)

    await db.commit()
    await db.refresh(contact)
    return contact


@router.delete("/contacts/{contact_id}")
async def delete_contact(
    contact_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Delete a contact."""
    contact = await db.get(Contact, contact_id)
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    await db.delete(contact)
    await db.commit()
    return {"status": "deleted"}


@router.get("/leads/{lead_id}/contacts", response_model=list[ContactResponse])
async def list_lead_contacts(
    lead_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """List all contacts for a lead."""
    result = await db.execute(
        select(Contact)
        .where(Contact.lead_id == lead_id)
        .order_by(Contact.is_primary.desc(), Contact.created_at)
    )
    return result.scalars().all()


# ============================================================================
# COMMUNICATIONS
# ============================================================================

@router.post("/log", response_model=CommunicationResponse)
async def log_communication(
    data: CommunicationCreate,
    db: AsyncSession = Depends(get_db)
):
    """Log a communication (email, call, meeting, etc.)."""
    # Verify lead exists
    lead = await db.get(Lead, data.lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    # Check cadence before logging outbound
    if data.direction == "outbound":
        cadence_check = await check_lead_cadence(data.lead_id, db)
        if not cadence_check.can_contact:
            # Log anyway but include warning
            pass  # We allow logging but UI should warn

    comm = CommunicationLog(**data.model_dump())
    db.add(comm)
    await db.commit()
    await db.refresh(comm)
    return comm


@router.get("/log/{comm_id}", response_model=CommunicationResponse)
async def get_communication(
    comm_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get a communication by ID."""
    comm = await db.get(CommunicationLog, comm_id)
    if not comm:
        raise HTTPException(status_code=404, detail="Communication not found")
    return comm


@router.patch("/log/{comm_id}", response_model=CommunicationResponse)
async def update_communication(
    comm_id: UUID,
    data: CommunicationUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update a communication (e.g., mark response received)."""
    comm = await db.get(CommunicationLog, comm_id)
    if not comm:
        raise HTTPException(status_code=404, detail="Communication not found")

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(comm, key, value)

    # If marking response received, set timestamp
    if data.response_received and not comm.response_received_at:
        comm.response_received_at = datetime.utcnow()
        comm.awaiting_response = False

    await db.commit()
    await db.refresh(comm)
    return comm


@router.get("/leads/{lead_id}/communications", response_model=list[CommunicationResponse])
async def list_lead_communications(
    lead_id: UUID,
    channel: Optional[str] = None,
    direction: Optional[str] = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """List communications for a lead with optional filters."""
    query = select(CommunicationLog).where(CommunicationLog.lead_id == lead_id)

    if channel:
        query = query.where(CommunicationLog.channel == channel)
    if direction:
        query = query.where(CommunicationLog.direction == direction)

    query = query.order_by(CommunicationLog.occurred_at.desc()).offset(offset).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


# ============================================================================
# TASKS
# ============================================================================

@router.post("/tasks", response_model=TaskResponse)
async def create_task(
    data: TaskCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new task/reminder."""
    task = Task(**data.model_dump())
    db.add(task)
    await db.commit()
    await db.refresh(task)

    # Add lead company name for response
    response = TaskResponse.model_validate(task)
    if task.lead_id:
        lead = await db.get(Lead, task.lead_id)
        if lead:
            response.lead_company_name = lead.company_name

    return response


@router.get("/tasks", response_model=list[TaskResponse])
async def list_tasks(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    due_before: Optional[date] = None,
    due_after: Optional[date] = None,
    lead_id: Optional[UUID] = None,
    assigned_to: Optional[UUID] = None,
    limit: int = Query(50, le=200),
    db: AsyncSession = Depends(get_db)
):
    """List tasks with filters."""
    query = select(Task)

    if status:
        query = query.where(Task.status == status)
    if priority:
        query = query.where(Task.priority == priority)
    if due_before:
        query = query.where(Task.due_date <= due_before)
    if due_after:
        query = query.where(Task.due_date >= due_after)
    if lead_id:
        query = query.where(Task.lead_id == lead_id)
    if assigned_to:
        query = query.where(Task.assigned_to == assigned_to)

    query = query.order_by(Task.due_date, Task.priority.desc()).limit(limit)
    result = await db.execute(query)
    tasks = result.scalars().all()

    # Enrich with lead names
    responses = []
    for task in tasks:
        response = TaskResponse.model_validate(task)
        if task.lead_id:
            lead = await db.get(Lead, task.lead_id)
            if lead:
                response.lead_company_name = lead.company_name
        responses.append(response)

    return responses


@router.get("/tasks/due-today", response_model=list[TaskResponse])
async def get_tasks_due_today(
    db: AsyncSession = Depends(get_db)
):
    """Get all tasks due today."""
    today = date.today()
    result = await db.execute(
        select(Task)
        .where(Task.due_date == today, Task.status == TaskStatus.PENDING.value)
        .order_by(Task.priority.desc())
    )
    tasks = result.scalars().all()

    responses = []
    for task in tasks:
        response = TaskResponse.model_validate(task)
        if task.lead_id:
            lead = await db.get(Lead, task.lead_id)
            if lead:
                response.lead_company_name = lead.company_name
        responses.append(response)

    return responses


@router.get("/tasks/overdue", response_model=list[TaskResponse])
async def get_overdue_tasks(
    db: AsyncSession = Depends(get_db)
):
    """Get all overdue tasks."""
    today = date.today()
    result = await db.execute(
        select(Task)
        .where(Task.due_date < today, Task.status == TaskStatus.PENDING.value)
        .order_by(Task.due_date, Task.priority.desc())
    )
    tasks = result.scalars().all()

    responses = []
    for task in tasks:
        response = TaskResponse.model_validate(task)
        if task.lead_id:
            lead = await db.get(Lead, task.lead_id)
            if lead:
                response.lead_company_name = lead.company_name
        responses.append(response)

    return responses


@router.patch("/tasks/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: UUID,
    data: TaskUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update a task."""
    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(task, key, value)

    await db.commit()
    await db.refresh(task)

    response = TaskResponse.model_validate(task)
    if task.lead_id:
        lead = await db.get(Lead, task.lead_id)
        if lead:
            response.lead_company_name = lead.company_name

    return response


@router.post("/tasks/{task_id}/complete", response_model=TaskResponse)
async def complete_task(
    task_id: UUID,
    data: TaskComplete,
    db: AsyncSession = Depends(get_db)
):
    """Mark a task as completed."""
    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    task.status = TaskStatus.COMPLETED.value
    task.completed_at = datetime.utcnow()
    task.completion_notes = data.completion_notes
    task.resulting_communication_id = data.resulting_communication_id

    await db.commit()
    await db.refresh(task)

    response = TaskResponse.model_validate(task)
    if task.lead_id:
        lead = await db.get(Lead, task.lead_id)
        if lead:
            response.lead_company_name = lead.company_name

    return response


@router.delete("/tasks/{task_id}")
async def delete_task(
    task_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Delete a task."""
    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    await db.delete(task)
    await db.commit()
    return {"status": "deleted"}


# ============================================================================
# EMAIL TEMPLATES
# ============================================================================

@router.get("/templates", response_model=list[EmailTemplateResponse])
async def list_templates(
    category: Optional[str] = None,
    active_only: bool = True,
    db: AsyncSession = Depends(get_db)
):
    """List email templates."""
    query = select(EmailTemplate)

    if category:
        query = query.where(EmailTemplate.category == category)
    if active_only:
        query = query.where(EmailTemplate.is_active == True)

    query = query.order_by(EmailTemplate.category, EmailTemplate.name)
    result = await db.execute(query)
    return result.scalars().all()


@router.post("/templates", response_model=EmailTemplateResponse)
async def create_template(
    data: EmailTemplateCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new email template."""
    template = EmailTemplate(**data.model_dump())
    db.add(template)
    await db.commit()
    await db.refresh(template)
    return template


@router.get("/templates/{template_id}", response_model=EmailTemplateResponse)
async def get_template(
    template_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get an email template by ID."""
    template = await db.get(EmailTemplate, template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    return template


@router.patch("/templates/{template_id}", response_model=EmailTemplateResponse)
async def update_template(
    template_id: UUID,
    data: EmailTemplateUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update an email template."""
    template = await db.get(EmailTemplate, template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(template, key, value)

    await db.commit()
    await db.refresh(template)
    return template


@router.post("/templates/render", response_model=EmailTemplateRendered)
async def render_template(
    data: EmailTemplateRender,
    db: AsyncSession = Depends(get_db)
):
    """Render an email template with variables."""
    template = await db.get(EmailTemplate, data.template_id)
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    subject = template.subject_template
    body = template.body_template

    for var, value in data.variables.items():
        placeholder = "{{" + var + "}}"
        subject = subject.replace(placeholder, value)
        body = body.replace(placeholder, value)

    return EmailTemplateRendered(subject=subject, body=body)


# ============================================================================
# CADENCE & SUMMARY
# ============================================================================

@router.get("/cadence", response_model=list[CadenceSettingsResponse])
async def list_cadence_settings(
    db: AsyncSession = Depends(get_db)
):
    """List all cadence settings."""
    result = await db.execute(select(CadenceSettings).order_by(CadenceSettings.stage))
    return result.scalars().all()


@router.get("/leads/{lead_id}/cadence-check", response_model=CadenceCheck)
async def check_cadence(
    lead_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Check if a lead can be contacted based on cadence settings."""
    return await check_lead_cadence(lead_id, db)


async def check_lead_cadence(lead_id: UUID, db: AsyncSession) -> CadenceCheck:
    """Internal function to check lead cadence."""
    lead = await db.get(Lead, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    # Get cadence settings for this stage
    result = await db.execute(
        select(CadenceSettings).where(
            or_(CadenceSettings.stage == lead.stage, CadenceSettings.stage.is_(None))
        ).order_by(CadenceSettings.stage.desc())  # Stage-specific first, then global
    )
    settings = result.scalars().first()

    if not settings:
        return CadenceCheck(can_contact=True)

    # Get recent communications
    week_ago = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    week_ago = week_ago.replace(day=week_ago.day - 7)

    result = await db.execute(
        select(CommunicationLog)
        .where(
            CommunicationLog.lead_id == lead_id,
            CommunicationLog.direction == "outbound",
            CommunicationLog.occurred_at >= week_ago
        )
        .order_by(CommunicationLog.occurred_at.desc())
    )
    recent_comms = result.scalars().all()

    touches_this_week = len(recent_comms)
    last_touch = recent_comms[0].occurred_at if recent_comms else None

    # Calculate days since last contact
    days_since = None
    if last_touch:
        days_since = (datetime.utcnow() - last_touch).days

    # Check if in cooling period
    in_cooling = False
    next_contact_date = None
    reason = None

    if last_touch and days_since is not None:
        if days_since < settings.min_days_between_touches:
            in_cooling = True
            from datetime import timedelta
            next_contact_date = (last_touch + timedelta(days=settings.min_days_between_touches)).date()
            reason = f"Cooling period: wait {settings.min_days_between_touches - days_since} more days"

    if touches_this_week >= settings.max_touches_per_week:
        in_cooling = True
        reason = f"Max touches per week ({settings.max_touches_per_week}) reached"

    return CadenceCheck(
        can_contact=not in_cooling,
        reason=reason,
        next_contact_date=next_contact_date,
        touches_this_week=touches_this_week,
        touches_this_month=touches_this_week,  # Simplified for now
        days_since_last_contact=days_since
    )


@router.get("/leads/{lead_id}/summary", response_model=LeadCommunicationSummaryResponse)
async def get_lead_summary(
    lead_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get communication summary for a lead."""
    summary = await db.get(LeadCommunicationSummary, lead_id)
    if not summary:
        # Return empty summary if none exists
        return LeadCommunicationSummaryResponse(lead_id=lead_id)
    return summary


# ============================================================================
# ACTIVITY TIMELINE
# ============================================================================

@router.get("/leads/{lead_id}/timeline", response_model=ActivityTimeline)
async def get_lead_timeline(
    lead_id: UUID,
    limit: int = Query(50, le=200),
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """Get activity timeline for a lead."""
    activities = []

    # Get communications
    result = await db.execute(
        select(CommunicationLog)
        .where(CommunicationLog.lead_id == lead_id)
        .order_by(CommunicationLog.occurred_at.desc())
        .limit(limit)
    )
    for comm in result.scalars():
        activities.append(ActivityItem(
            id=comm.id,
            activity_type="communication",
            sub_type=comm.channel,
            direction=comm.direction,
            title=comm.subject or f"{comm.channel.capitalize()} - {comm.direction}",
            description=comm.summary or comm.body[:200] if comm.body else None,
            occurred_at=comm.occurred_at,
            created_by=comm.created_by
        ))

    # Get tasks
    result = await db.execute(
        select(Task)
        .where(Task.lead_id == lead_id)
        .order_by(Task.created_at.desc())
        .limit(limit)
    )
    for task in result.scalars():
        activities.append(ActivityItem(
            id=task.id,
            activity_type="task",
            sub_type=task.task_type,
            direction=None,
            title=task.title,
            description=task.description,
            occurred_at=task.completed_at or task.created_at,
            created_by=task.created_by
        ))

    # Sort by date
    activities.sort(key=lambda x: x.occurred_at, reverse=True)

    return ActivityTimeline(
        lead_id=lead_id,
        activities=activities[offset:offset + limit],
        total_count=len(activities)
    )


# ============================================================================
# QUICK ACTIONS
# ============================================================================

@router.post("/leads/{lead_id}/quick-email")
async def quick_log_email(
    lead_id: UUID,
    subject: str,
    body: str,
    to_email: str,
    contact_id: Optional[UUID] = None,
    awaiting_response: bool = True,
    db: AsyncSession = Depends(get_db)
):
    """Quick action to log an outbound email."""
    comm = CommunicationLog(
        lead_id=lead_id,
        contact_id=contact_id,
        direction="outbound",
        channel="email",
        subject=subject,
        body=body,
        email_to=to_email,
        awaiting_response=awaiting_response,
        occurred_at=datetime.utcnow()
    )
    db.add(comm)

    # Create follow-up task
    task = Task(
        lead_id=lead_id,
        contact_id=contact_id,
        title=f"Follow up on: {subject}",
        task_type="follow_up",
        due_date=date.today().replace(day=date.today().day + 5),
        priority="medium"
    )
    db.add(task)

    await db.commit()
    await db.refresh(comm)

    return {"communication_id": comm.id, "follow_up_task_created": True}


@router.post("/leads/{lead_id}/quick-call")
async def quick_log_call(
    lead_id: UUID,
    outcome: str,  # connected, voicemail, no_answer, busy
    duration_seconds: Optional[int] = None,
    notes: Optional[str] = None,
    contact_id: Optional[UUID] = None,
    db: AsyncSession = Depends(get_db)
):
    """Quick action to log a call."""
    comm = CommunicationLog(
        lead_id=lead_id,
        contact_id=contact_id,
        direction="outbound",
        channel="call",
        call_outcome=outcome,
        call_duration_seconds=duration_seconds,
        summary=notes,
        occurred_at=datetime.utcnow()
    )
    db.add(comm)

    # Create follow-up task if voicemail or no answer
    if outcome in ["voicemail", "no_answer"]:
        task = Task(
            lead_id=lead_id,
            contact_id=contact_id,
            title="Follow up call - no answer",
            task_type="call",
            due_date=date.today().replace(day=date.today().day + 2),
            priority="medium"
        )
        db.add(task)

    await db.commit()
    await db.refresh(comm)

    return {"communication_id": comm.id, "outcome": outcome}
