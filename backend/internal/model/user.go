package model

import (
	"gorm.io/gorm"
)

type UserRole string

const (
	RoleUser  UserRole = "user"
	RoleAdmin UserRole = "admin"
	RoleAgent UserRole = "agent"
)

type User struct {
	gorm.Model
	Username string `gorm:"uniqueIndex;size:50;not null" json:"username"`
	Password string `json:"-"`

	Role UserRole `gorm:"type:varchar(20);not null;default:'user';index" json:"role"`

	Avatar string `json:"avatar"`
}
